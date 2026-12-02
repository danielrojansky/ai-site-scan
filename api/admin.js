// Admin panel data: /api/admin?do=<action>  (the page is /admin)
// Only the owner may call it: a signed-in Supabase user whose confirmed email is ADMIN_EMAIL.
// Everyone else gets 401 (not logged in) or 403 (another account). The browser never reads these tables itself.
//   GET  stats        ?days=30   totals, scans per day, top sites, countries (SQL function admin_stats)
//   GET  scans        ?days=30&host=   latest scans (max 1000), with the user's email when logged in
// Stats and scans leave out example.com and other test domains, the demo sites react.dev, anthropic.com and
// excalidraw.com, and getaisitescan.com (SQL function admin_hidden_host). The rows stay in scan_log.
//   GET  leads                   emails from the "Email me this report" form, with the marketing opt-in
//   GET  users                   accounts (email code or Google), with plan, credits used and reports
//   POST unsubscribe  {email}    stop marketing to this email (all its sites)
// Settings: SUPABASE_SECRET_KEY.

const { send, readJson, limited, clientIp } = require("./_lib");
const { db, dbReady, userFrom } = require("./_db");

const ADMIN_EMAIL = "daniel.rojansky@gmail.com";
const DAY = 864e5;

const days = (q) => Math.min(365, Math.max(1, parseInt(q.get("days") || "30", 10) || 30));

async function allUsers() {
  const out = [];
  for (let page = 1; page <= 20; page++) {
    const { data, error } = await db().auth.admin.listUsers({ page, perPage: 1000 });
    if (error) throw new Error(error.message);
    const list = (data && data.users) || [];
    out.push(...list);
    if (list.length < 1000) break;
  }
  return out;
}

async function stats(q) {
  const { data, error } = await db().rpc("admin_stats", { p_days: days(q) });
  if (error) throw new Error(error.message);
  return { ok: true, days: days(q), ...data };
}

async function scans(q) {
  const since = new Date(Date.now() - days(q) * DAY).toISOString();
  // scan_log_visible: scan_log without test domains, the home page's demo sites and our own site (admin_hidden_host)
  let s = db().from("scan_log_visible").select("created_at,host,url,status,score,cached,fresh,country,visitor,user_id,duration_ms,source")
    .gte("created_at", since).order("created_at", { ascending: false }).limit(1000);
  const host = String(q.get("host") || "").trim().toLowerCase();
  if (host) s = s.ilike("host", "%" + host.replace(/[%_\\]/g, "") + "%");
  const { data, error } = await s;
  if (error) throw new Error(error.message);
  const ids = [...new Set((data || []).map((r) => r.user_id).filter(Boolean))];
  const emails = {};
  if (ids.length) for (const u of await allUsers()) if (ids.includes(u.id)) emails[u.id] = u.email;
  return { ok: true, rows: (data || []).map((r) => ({ ...r, email: r.user_id ? emails[r.user_id] || "" : "" })) };
}

async function leads() {
  const { data, error } = await db().from("leads")
    .select("email,host,score,reminder,marketing,marketing_at,consent_text,unsubscribed_at,country,requests,created_at,last_at")
    .order("last_at", { ascending: false }).limit(5000);
  if (error) throw new Error(error.message);
  return { ok: true, rows: data || [] };
}

async function users() {
  const [list, g, r] = await Promise.all([
    allUsers(),
    db().from("grants").select("user_id,plan,reports_total,reports_used,polar_order_id,revoked_at,valid_until,created_at"),
    db().from("reports").select("user_id,host,created_at").order("created_at", { ascending: false }).limit(5000),
  ]);
  if (g.error) throw new Error(g.error.message);
  if (r.error) throw new Error(r.error.message);
  const now = Date.now();
  const rows = list.map((u) => {
    const gs = (g.data || []).filter((x) => x.user_id === u.id);
    const paid = gs.filter((x) => !String(x.polar_order_id).startsWith("pass:"));
    const pass = gs.filter((x) => String(x.polar_order_id).startsWith("pass:"));
    const live = gs.filter((x) => !x.revoked_at && (!x.valid_until || Date.parse(x.valid_until) > now));
    const reps = (r.data || []).filter((x) => x.user_id === u.id);
    const plan = live.some((x) => x.plan === "pro" && !String(x.polar_order_id).startsWith("pass:")) ? "pro"
      : paid.some((x) => !x.revoked_at) ? "single" : pass.length ? "tester" : paid.length ? "refunded" : "free";
    return {
      email: u.email || "",
      name: (u.user_metadata && (u.user_metadata.full_name || u.user_metadata.name)) || "",
      provider: (u.app_metadata && u.app_metadata.provider) || "",
      created_at: u.created_at,
      last_sign_in_at: u.last_sign_in_at || null,
      plan,
      orders: paid.length,
      refunded: paid.filter((x) => x.revoked_at).length,
      credits_total: gs.reduce((n, x) => n + x.reports_total, 0),
      credits_used: gs.reduce((n, x) => n + x.reports_used, 0),
      reports: reps.length,
      sites: [...new Set(reps.map((x) => x.host))].slice(0, 20).join(" "),
    };
  }).sort((a, b) => Date.parse(b.created_at) - Date.parse(a.created_at));
  return { ok: true, rows };
}

async function unsubscribe(body) {
  const email = String(body.email || "").trim().toLowerCase();
  if (!email || email.length > 254) return [400, { error: "Missing email." }];
  const { data, error } = await db().from("leads").update({ marketing: false, unsubscribed_at: new Date().toISOString() })
    .eq("email", email).select("email");
  if (error) throw new Error(error.message);
  return [200, { ok: true, updated: (data || []).length }];
}

module.exports = async (req, res) => {
  if (!dbReady()) return send(res, 503, { error: "The database is not set up." });
  const ip = clientIp(req);
  if (limited("admin:ip:" + ip, 120, 10 * 60 * 1000)) return send(res, 429, { error: "Too many requests." });
  const user = await userFrom(req);
  if (!user) return send(res, 401, { error: "Please log in." });
  const email = String(user.email || "").toLowerCase();
  if (email !== ADMIN_EMAIL || !user.email_confirmed_at) {
    console.warn(`admin denied user=${user.id}`);
    return send(res, 403, { error: "This page is only for the site owner." });
  }
  const q = new URL(req.url, "http://x").searchParams;
  const action = q.get("do") || "";
  try {
    if (req.method === "GET") {
      if (action === "stats") return send(res, 200, await stats(q));
      if (action === "scans") return send(res, 200, await scans(q));
      if (action === "leads") return send(res, 200, await leads());
      if (action === "users") return send(res, 200, await users());
    } else if (req.method === "POST") {
      if (action === "unsubscribe") {
        const [code, body] = await unsubscribe(await readJson(req, 2000));
        return send(res, code, body);
      }
    }
    return send(res, 404, { error: "Unknown action." });
  } catch (e) {
    console.error(`admin ${action} failed:`, e && e.message);
    return send(res, 500, { error: "Could not load the data: " + String((e && e.message) || "error").slice(0, 200) });
  }
};

module.exports.ADMIN_EMAIL = ADMIN_EMAIL;
