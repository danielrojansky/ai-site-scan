// Accounts and saved reports: /api/account?do=<action>
// Every action needs a signed-in user: "Authorization: Bearer <Supabase access token>".
// Since 5.0 the full report is free. A login (Google, or an email code on the account page) is the only gate.
//   GET  me        account, sites with a full report, saved reports (no report text)
//   GET  report    one saved report with its guide (?id=)
//   POST unlock    {url, scan_key}                     -> the full report for this scan result (same scan = same row)
//   POST save      {report_id, score, summary, guide_md, email} -> stores the report; emails it once unless email is false
// One function for all actions keeps the project well under the Vercel Hobby function limit.
// Settings: SUPABASE_SECRET_KEY, RESEND_API_KEY + EMAIL_FROM.

const { env, send, readJson, limited, clientIp, hostOf, siteUrl, esc, sendEmail, emailReady } = require("./_lib");
const { db, dbReady, userFrom, UUID } = require("./_db");

async function me(user) {
  const { data, error } = await db().from("reports").select("id,host,url,kind,score,created_at,emailed_at,scan_key")
    .eq("user_id", user.id).not("guide_md", "is", null).order("created_at", { ascending: false }).limit(200);
  if (error) throw new Error(error.message);
  const reports = data || [];
  const sites = [...new Set(reports.map((r) => r.host))].map((host) => ({ host }));
  return { ok: true, email: user.email, sites, reports };
}

async function unlock(user, body) {
  const host = hostOf(body.url), key = String(body.scan_key || "").slice(0, 120);
  if (!host || !key) return [400, { error: "Scan a site first." }];
  const find = () => db().from("reports").select("id,kind").eq("user_id", user.id).eq("host", host).eq("scan_key", key).limit(1);
  let { data: found } = await find();
  if (!found || !found[0]) {
    const ins = await db().from("reports").insert({ user_id: user.id, host, url: String(body.url).slice(0, 2048), scan_key: key, kind: "full" }).select("id,kind").single();
    if (ins.error) ({ data: found } = await find());  // two tabs at once: the unique rule keeps one row
    else found = [ins.data];
  }
  if (!found || !found[0]) { console.error("unlock failed host=" + host); return [502, { error: "Could not open the report. Try again in a minute." }]; }
  console.log(`unlock host=${host}`);
  return [200, { ok: true, report_id: found[0].id, kind: found[0].kind, host }];
}

function reportEmail(user, rep, guide) {
  const link = `${siteUrl()}/?view=reports&report=${rep.id}`;
  const score = rep.score == null ? "" : ` Score: ${rep.score} of 100.`;
  const subject = `Your AI Site Scan report for ${rep.host}`;
  const html = `<p>Hi,</p><p>Here is the full AI readiness report for <b>${esc(rep.host)}</b>.${esc(score)}</p>
<p>The fix guide is attached as a Markdown file. Give it to your developer or paste it into your AI coding tool.</p>
<p><a href="${esc(link)}">Open the report in My sites</a>. Log in with ${esc(user.email)}.</p>
<p>Questions? Reply to this email.</p><p>AI Site Scan</p>`;
  const text = `Here is the full AI readiness report for ${rep.host}.${score}\nThe fix guide is attached as a Markdown file.\nOpen it in My sites: ${link}\nLog in with ${user.email}.\n\nAI Site Scan`;
  return { to: user.email, subject, html, text, replyTo: env("SUPPORT_EMAIL", "support@getaisitescan.com"),
    attachments: [{ filename: `ai-fix-guide-${rep.host}.md`, content: Buffer.from(guide, "utf8").toString("base64"), content_type: "text/markdown; charset=utf-8" }],
    tags: [{ name: "kind", value: "report" }] };
}

// The signed-in address also goes to the leads list in the admin panel, so one list shows everyone
// who asked for a full report (email or Google). No marketing opt-in from a login.
async function saveLead(req, user, rep) {
  try {
    const { error } = await db().rpc("upsert_lead", {
      p_email: String(user.email).toLowerCase(), p_host: rep.host, p_score: Number.isInteger(rep.score) ? rep.score : null, p_reminder: false,
      p_marketing: false, p_consent: null, p_country: String(req.headers["x-vercel-ip-country"] || "").slice(0, 8) || null,
    });
    if (error) console.error("lead save failed:", error.message);
  } catch (e) {
    console.error("lead save failed:", e && e.message);
  }
}

async function save(user, body, req) {
  const id = String(body.report_id || ""), guide = String(body.guide_md || "");
  if (!UUID.test(id) || !guide) return [400, { error: "Missing report." }];
  if (guide.length > 400000) return [413, { error: "The report is too large." }];
  const score = Number.isFinite(Number(body.score)) ? Math.round(Number(body.score)) : null;
  let summary = body.summary && typeof body.summary === "object" ? body.summary : null;
  if (summary && JSON.stringify(summary).length > 20000) summary = null;
  const { data: rep, error } = await db().from("reports").update({ guide_md: guide, score, summary })
    .eq("id", id).eq("user_id", user.id).select("id,host,score,emailed_at").single();
  if (error || !rep) return [404, { error: "Report not found." }];
  let emailed = !!rep.emailed_at;
  if (body.email !== false) {
    await saveLead(req, user, rep);
    if (!emailed && emailReady()) {
      const r = await sendEmail(reportEmail(user, rep, guide));
      if (r.ok) { emailed = true; await db().from("reports").update({ emailed_at: new Date().toISOString() }).eq("id", id); }
      else console.error(`report email failed: ${r.error}`);
    }
  }
  return [200, { ok: true, emailed }];
}

async function report(user, id) {
  if (!UUID.test(id)) return [400, { error: "Missing report." }];
  const { data, error } = await db().from("reports").select("id,host,url,kind,score,summary,guide_md,created_at").eq("id", id).eq("user_id", user.id).single();
  if (error || !data) return [404, { error: "Report not found." }];
  return [200, { ok: true, report: data }];
}

module.exports = async (req, res) => {
  const action = String(new URL(req.url, "http://local").searchParams.get("do") || "");
  if (!dbReady()) return send(res, 503, { error: "Accounts are not set up yet." });
  if (limited("acct:" + clientIp(req), 120, 10 * 60 * 1000)) return send(res, 429, { error: "Too many requests. Wait a few minutes." });
  const user = await userFrom(req);
  if (!user) return send(res, 401, { error: "Please log in again." });
  try {
    if (req.method === "GET") {
      if (action === "me") return send(res, 200, await me(user));
      if (action === "report") { const [s, b] = await report(user, String(new URL(req.url, "http://local").searchParams.get("id") || "")); return send(res, s, b); }
      return send(res, 404, { error: "Unknown action." });
    }
    if (req.method !== "POST") return send(res, 405, { error: "Use GET or POST." });
    const body = await readJson(req, 450000);
    const fn = { unlock, save }[action];
    if (!fn) return send(res, 404, { error: "Unknown action." });
    const [s, b] = await fn(user, body, req);
    return send(res, s, b);
  } catch (e) {
    console.error(`account ${action} failed:`, (e && e.stack) || e);
    return send(res, e.status || 500, { error: e.status ? e.message : "Something went wrong. Try again." });
  }
};

module.exports.reportEmail = reportEmail;
