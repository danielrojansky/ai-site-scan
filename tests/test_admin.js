// Admin panel and lead tests with a fake Supabase and Resend: node tests/test_admin.js
const assert = require("node:assert/strict");
const path = require("node:path");
const ROOT = process.argv[2] || path.join(__dirname, "..");
process.env.SUPABASE_SECRET_KEY = "sb_secret_test";
process.env.RESEND_API_KEY = "re_test"; process.env.EMAIL_FROM = "AI Site Scan <support@getaisitescan.com>";

const OWNER = { id: "11111111-1111-4111-8111-111111111111", email: "Daniel.Rojansky@gmail.com", email_confirmed_at: "2026-11-28T10:00:00Z" };
const OTHER = { id: "22222222-2222-4222-8222-222222222222", email: "buyer@example.com", email_confirmed_at: "2026-11-28T10:00:00Z" };
const UNCONFIRMED = { ...OWNER, email_confirmed_at: null };
let rpcCalls = [], queries = [];
const TABLES = {
  scan_log_visible: [{ created_at: "2026-12-02T10:00:00Z", host: "a.com", url: "https://a.com", status: 200, score: 70, cached: false, fresh: false, country: "IL", visitor: "v1", user_id: OTHER.id, duration_ms: 9000 }],
  leads: [{ email: "lead@x.com", host: "a.com", marketing: true }],
  grants: [{ user_id: OTHER.id, plan: "single", reports_total: 1, reports_used: 1, polar_order_id: "ord-1", revoked_at: null, valid_until: null }],
  reports: [{ user_id: OTHER.id, host: "a.com", created_at: "2026-12-01T10:00:00Z" }],
};
function q(table) {
  const st = { table, ops: [] };
  queries.push(st);
  const p = new Proxy({}, {
    get(_, k) {
      if (k === "then") return (res) => res({ data: st.ops.some((o) => o[0] === "update") ? [{ email: "lead@x.com" }] : TABLES[table] || [], error: null });
      return (...a) => { st.ops.push([k, ...a]); return p; };
    },
  });
  return p;
}
const fakeDb = {
  from: q,
  rpc: async (name, args) => { rpcCalls.push({ name, args }); return name === "admin_stats" ? { data: { scans: 3, per_day: [] }, error: null } : { data: null, error: null }; },
  auth: { admin: { listUsers: async () => ({ data: { users: [OWNER, OTHER] }, error: null }) } },
};
const dbmod = require(path.join(ROOT, "api", "_db.js"));
dbmod.db = () => fakeDb;
dbmod.userFrom = async (req) => ({ "Bearer owner": OWNER, "Bearer other": OTHER, "Bearer unconfirmed": UNCONFIRMED })[req.headers.authorization] || null;

let fetches = [];
global.fetch = async (url, opts = {}) => {
  const u = new URL(url); const body = opts.body ? JSON.parse(opts.body) : null;
  fetches.push({ path: u.pathname, host: u.hostname, body });
  if (u.pathname === "/api/scan") return { ok: true, status: 200, json: async () => ({ score: 64, url: "https://" + u.searchParams.get("url"), actions: [] }) };
  if (u.pathname === "/api/config") return { ok: true, status: 200, json: async () => ({}) };
  if (u.hostname === "api.resend.com") return { ok: true, status: 200, json: async () => ({ id: "em_1" }) };
  return { ok: false, status: 599, json: async () => ({}) };
};
const mkReq = ({ method = "GET", url, body, auth = "owner", headers = {} }) => ({ method, url, headers: { authorization: auth ? "Bearer " + auth : "", "x-forwarded-for": "9.9.9." + Math.floor(Math.random() * 200), ...headers }, rawBody: Buffer.from(body == null ? "" : JSON.stringify(body)) });
const mkRes = () => ({ statusCode: 0, h: {}, b: "", setHeader(k, v) { this.h[k] = v; }, end(b) { this.b = b; }, json() { return JSON.parse(this.b); } });
const call = async (h, req) => { const r = mkRes(); await h(req, r); return r; };

(async () => {
  let n = 0; const t = async (name, fn) => { rpcCalls = []; queries = []; fetches = []; await fn(); n++; console.log("ok", name); };
  const admin = require(path.join(ROOT, "api", "admin.js"));
  const email = require(path.join(ROOT, "api", "email.js"));

  await t("admin: 401 without login", async () => {
    assert.equal((await call(admin, mkReq({ url: "/api/admin?do=stats", auth: "" }))).statusCode, 401);
  });
  await t("admin: 403 for any other account, no data", async () => {
    const r = await call(admin, mkReq({ url: "/api/admin?do=leads", auth: "other" }));
    assert.equal(r.statusCode, 403); assert.ok(!r.b.includes("lead@x.com")); assert.equal(queries.length, 0);
  });
  await t("admin: 403 when the owner email is not confirmed", async () => {
    assert.equal((await call(admin, mkReq({ url: "/api/admin?do=stats", auth: "unconfirmed" }))).statusCode, 403);
  });
  await t("admin: owner gets stats (days clamped to 365)", async () => {
    const r = await call(admin, mkReq({ url: "/api/admin?do=stats&days=9999" }));
    assert.equal(r.statusCode, 200); assert.equal(r.json().scans, 3);
    assert.deepEqual(rpcCalls[0], { name: "admin_stats", args: { p_days: 365 } });
  });
  await t("admin: scans carry the logged-in user's email", async () => {
    const r = await call(admin, mkReq({ url: "/api/admin?do=scans&days=7&host=A.com" }));
    const d = r.json(); assert.equal(r.statusCode, 200); assert.equal(d.rows[0].email, OTHER.email);
    assert.ok(queries[0].ops.some((o) => o[0] === "ilike" && o[2] === "%a.com%"));
    assert.equal(queries[0].table, "scan_log_visible");  // example, demo and own sites are hidden
  });
  await t("admin: users with plan and credits", async () => {
    const d = (await call(admin, mkReq({ url: "/api/admin?do=users" }))).json();
    const b = d.rows.find((x) => x.email === OTHER.email);
    assert.equal(b.plan, "single"); assert.equal(b.orders, 1); assert.equal(b.credits_used, 1); assert.equal(b.reports, 1); assert.equal(b.sites, "a.com");
  });
  await t("admin: unsubscribe sets marketing off", async () => {
    const r = await call(admin, mkReq({ method: "POST", url: "/api/admin?do=unsubscribe", body: { email: " Lead@X.com " } }));
    assert.equal(r.statusCode, 200); assert.equal(r.json().updated, 1);
    const up = queries[0].ops.find((o) => o[0] === "update")[1];
    assert.equal(up.marketing, false); assert.ok(up.unsubscribed_at);
    assert.ok(queries[0].ops.some((o) => o[0] === "eq" && o[1] === "email" && o[2] === "lead@x.com"));
  });
  await t("admin: unknown action is 404", async () => {
    assert.equal((await call(admin, mkReq({ url: "/api/admin?do=drop" }))).statusCode, 404);
  });

  await t("email: saves the lead with marketing consent and our own box text", async () => {
    const r = await call(email, mkReq({ method: "POST", url: "/api/email", auth: "", headers: { "x-vercel-ip-country": "IL" },
      body: { email: "New@Lead.com", url: "https://www.b.com", reminder: false, marketing: true, consent_text: "fake text" } }));
    assert.equal(r.statusCode, 200, r.b);
    const c = rpcCalls.find((x) => x.name === "upsert_lead");
    assert.equal(c.args.p_email, "new@lead.com"); assert.equal(c.args.p_host, "b.com"); assert.equal(c.args.p_score, 64);
    assert.equal(c.args.p_marketing, true); assert.match(c.args.p_consent, /tips and offers/); assert.ok(!c.args.p_consent.includes("fake"));
    assert.equal(c.args.p_country, "IL");
    const mail = fetches.find((f) => f.host === "api.resend.com");
    assert.match(mail.body.html, /unsubscribe/); assert.ok(!mail.body.html.includes("No other emails"));
  });
  await t("email: no tick means no consent, footer keeps 'No other emails'", async () => {
    await call(email, mkReq({ method: "POST", url: "/api/email", auth: "", body: { email: "plain@lead.com", url: "c.com" } }));
    const c = rpcCalls.find((x) => x.name === "upsert_lead");
    assert.equal(c.args.p_marketing, false); assert.equal(c.args.p_consent, null);
    assert.match(fetches.find((f) => f.host === "api.resend.com").body.html, /No other emails/);
  });
  console.log(`\n${n} admin tests passed`);
})().catch((e) => { console.error(e); process.exit(1); });
