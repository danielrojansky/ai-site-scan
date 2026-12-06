// Account, report email, config and self-check tests with a fake Supabase, Resend and scan: node tests/test_accounts.js
// Since 5.0 the full report is free: a Google login or an email address opens it.
const assert = require("node:assert/strict");
const path = require("node:path");
const ROOT = process.argv[2] || path.join(__dirname, "..");
process.env.SUPABASE_SECRET_KEY = "sb_secret_test";
process.env.LOGIN_GOOGLE = "1";
process.env.RESEND_API_KEY = "re_test"; process.env.EMAIL_FROM = "AI Site Scan <support@getaisitescan.com>";
process.env.OWNER_EMAIL = "owner@example.com";
let FAKE_CFG = { gate: true, email: true, supabase: { google: true } };

const USER = { id: "22222222-2222-4222-8222-222222222222", email: "Visitor@Example.com" };
const RID = "33333333-3333-4333-8333-333333333333";
let rpcCalls = [], updates = [], inserts = [], reportsRows = [], insertError = null;
function q(table) {
  const st = { table, filters: [] };
  const p = {
    select() { return p; }, delete() { return p; }, lt() { return p; }, order() { return p; }, not() { return p; }, limit() { return p; },
    eq(k, v) { st.filters.push([k, v]); return p; },
    update(v) { updates.push({ table, v }); st.update = v; return p; },
    insert(v) { inserts.push({ table, v }); st.insert = v; return p; },
    single() {
      if (st.insert) return Promise.resolve(insertError ? { data: null, error: insertError } : { data: { id: RID, kind: "full" }, error: null });
      if (st.update) return Promise.resolve({ data: { id: st.filters.find((f) => f[0] === "id")[1], host: "a.com", score: 80, emailed_at: null }, error: null });
      return Promise.resolve({ data: null, error: { message: "none" } });
    },
    then(res) {
      if (table === "reports") return res({ data: reportsRows.filter((r) => st.filters.every(([k, v]) => r[k] === undefined || r[k] === v)), error: null });
      res({ data: [], error: null });
    },
  };
  return p;
}
const fakeDb = { from: q, rpc: async (name, args) => { rpcCalls.push({ name, args }); return { data: null, error: null }; } };
const dbmod = require(path.join(ROOT, "api", "_db.js"));
dbmod.db = () => fakeDb;
dbmod.userFrom = async (req) => (req.headers.authorization === "Bearer good" ? USER : null);

let fetches = [];
global.fetch = async (url, opts = {}) => {
  const u = new URL(url); const body = opts.body ? JSON.parse(opts.body) : null;
  fetches.push({ url: u.toString(), path: u.pathname, method: opts.method || "GET", body, headers: opts.headers });
  if (u.pathname === "/api/scan") return { ok: true, status: 200, json: async () => ({ score: 95, url: "https://" + u.searchParams.get("url"), actions: [{ label: "Add JSON-LD", priority: "high", gain: 8 }] }) };
  if (u.pathname === "/api/config") return { ok: true, status: 200, json: async () => FAKE_CFG };
  if (u.hostname === "api.resend.com") return { ok: true, status: 200, json: async () => ({ id: "em_1" }) };
  return { ok: false, status: 599, json: async () => ({}) };
};
const mkReq = ({ method = "GET", url, body, auth = "good", headers = {} }) => ({ method, url, headers: { authorization: auth ? "Bearer " + auth : "", "x-forwarded-for": "9.9.9." + Math.floor(Math.random() * 200), ...headers }, rawBody: Buffer.from(body == null ? "" : typeof body === "string" ? body : JSON.stringify(body)) });
const mkRes = () => ({ statusCode: 0, h: {}, b: "", setHeader(k, v) { this.h[k] = v; }, end(b) { this.b = b; }, json() { return JSON.parse(this.b); } });
const call = async (h, req) => { const r = mkRes(); await h(req, r); return r; };

(async () => {
  let n = 0; const t = async (name, fn) => { rpcCalls = []; updates = []; inserts = []; fetches = []; reportsRows = []; insertError = null; await fn(); n++; console.log("ok", name); };
  const acct = require(path.join(ROOT, "api", "account.js"));

  await t("account: 401 without login", async () => {
    const r = await call(acct, mkReq({ url: "/api/account?do=me", auth: "" })); assert.equal(r.statusCode, 401);
  });
  await t("account: me lists saved reports and their sites, no plans or credits", async () => {
    reportsRows = [{ id: RID, host: "a.com", user_id: USER.id }, { id: "r2", host: "a.com", user_id: USER.id }, { id: "r3", host: "b.com", user_id: USER.id }];
    const r = await call(acct, mkReq({ url: "/api/account?do=me" })); const d = r.json();
    assert.equal(r.statusCode, 200); assert.equal(d.email, USER.email);
    assert.deepEqual(d.sites, [{ host: "a.com" }, { host: "b.com" }]); assert.equal(d.reports.length, 3);
    assert.equal(d.credits, undefined); assert.equal(d.subscribed, undefined);
  });
  await t("unlock: free, no credit needed, a new report row for this scan", async () => {
    const r = await call(acct, mkReq({ method: "POST", url: "/api/account?do=unlock", body: { url: "https://www.a.com/x", scan_key: "a.com|2026-12-06 10:00 UTC" } }));
    assert.equal(r.statusCode, 200, r.b); assert.equal(r.json().report_id, RID); assert.equal(r.json().host, "a.com");
    assert.deepEqual(inserts[0].v, { user_id: USER.id, host: "a.com", url: "https://www.a.com/x", scan_key: "a.com|2026-12-06 10:00 UTC", kind: "full" });
    assert.equal(rpcCalls.length, 0, "no claim_report or credits");
  });
  await t("unlock: the same scan again returns the same row and inserts nothing", async () => {
    reportsRows = [{ id: "old-row", kind: "full", user_id: USER.id, host: "a.com", scan_key: "k1" }];
    const r = await call(acct, mkReq({ method: "POST", url: "/api/account?do=unlock", body: { url: "a.com", scan_key: "k1" } }));
    assert.equal(r.json().report_id, "old-row"); assert.equal(inserts.length, 0);
  });
  await t("unlock: a missing scan is a 400", async () => {
    const r = await call(acct, mkReq({ method: "POST", url: "/api/account?do=unlock", body: { url: "a.com" } }));
    assert.equal(r.statusCode, 400);
  });
  await t("save with email: stores the guide, emails it with the file, saves the login as a lead", async () => {
    const r = await call(acct, mkReq({ method: "POST", url: "/api/account?do=save", headers: { "x-vercel-ip-country": "IL" }, body: { report_id: RID, score: 80, summary: { band: "good" }, guide_md: "# Guide\n" } }));
    assert.equal(r.statusCode, 200); assert.equal(r.json().emailed, true);
    const em = fetches.find((f) => f.url.includes("resend")); assert.equal(em.body.to[0], USER.email);
    assert.equal(em.body.attachments[0].filename, "ai-fix-guide-a.com.md");
    assert.equal(Buffer.from(em.body.attachments[0].content, "base64").toString(), "# Guide\n");
    assert.ok(updates.some((u) => u.v.emailed_at));
    const lead = rpcCalls.find((c) => c.name === "upsert_lead").args;
    assert.equal(lead.p_email, "visitor@example.com"); assert.equal(lead.p_host, "a.com"); assert.equal(lead.p_marketing, false); assert.equal(lead.p_country, "IL");
  });
  await t("save with email: false (a logged-in user's new scan): saved, no email, no lead", async () => {
    const r = await call(acct, mkReq({ method: "POST", url: "/api/account?do=save", body: { report_id: RID, score: 80, guide_md: "# G\n", email: false } }));
    assert.equal(r.json().emailed, false); assert.ok(!fetches.some((f) => f.url.includes("resend"))); assert.equal(rpcCalls.length, 0);
  });
  await t("old paid actions are gone", async () => {
    for (const a of ["checkout", "portal", "sync", "redeem"]) {
      const r = await call(acct, mkReq({ method: "POST", url: "/api/account?do=" + a, body: {} })); assert.equal(r.statusCode, 404, a);
    }
  });

  const lib = require(path.join(ROOT, "api", "_lib.js"));
  await t("report link: signed for a host, checked, expires, cannot be changed", async () => {
    const tok = lib.signLink("a.com");
    assert.deepEqual(Object.keys(lib.verifyLink(tok)), ["host", "exp"]); assert.equal(lib.verifyLink(tok).host, "a.com");
    assert.ok(!Buffer.from(tok.split(".")[0], "base64url").toString().includes("@"), "no email in the token");
    const forged = Buffer.from("b.com." + tok.split(".")[0].length).toString("base64url") + "." + tok.split(".")[1];
    assert.equal(lib.verifyLink(forged), null);
    assert.equal(lib.verifyLink(tok, Date.now() + 31 * 864e5), null, "expired after 30 days");
    assert.equal(lib.verifyLink("x' or 1=1"), null); assert.equal(lib.verifyLink(""), null);
  });

  const mail = require(path.join(ROOT, "api", "email.js"));
  await t("report email: a signed link to every fix, no buy link, lead saved", async () => {
    const r = await call(mail, mkReq({ method: "POST", url: "/api/email", auth: "", body: { email: "lead@example.com", url: "example.com", marketing: true } }));
    assert.equal(r.statusCode, 200, r.b);
    const sent = fetches.find((f) => f.url.includes("resend.com"));
    assert.ok(!sent.body.html.includes("buy=1") && !/\$19|Polar|refund/i.test(sent.body.html), "no paid wording");
    const m = sent.body.html.match(/\/\?url=example\.com&amp;r=([A-Za-z0-9_-]+\.[A-Za-z0-9_-]+)/);
    assert.ok(m, "signed link in the email"); assert.equal(lib.verifyLink(m[1]).host, "example.com");
    assert.match(sent.body.text, /r=[A-Za-z0-9_-]+\./);
    const lead = rpcCalls.find((c) => c.name === "upsert_lead").args; assert.equal(lead.p_email, "lead@example.com"); assert.equal(lead.p_marketing, true);
  });
  await t("report link check: GET /api/email?r= says which site, a bad link is refused", async () => {
    let r = await call(mail, mkReq({ url: "/api/email?r=" + lib.signLink("example.com"), auth: "" }));
    assert.equal(r.json().ok, true); assert.equal(r.json().host, "example.com"); assert.ok(Date.parse(r.json().until) > Date.now());
    r = await call(mail, mkReq({ url: "/api/email?r=abc.def", auth: "" }));
    assert.equal(r.json().ok, false); assert.match(r.json().error, /expired or is not valid/);
  });

  const cron = require(path.join(ROOT, "api", "cron-selfcheck.js"));
  await t("self-check: alerts when Google login or email is off", async () => {
    FAKE_CFG = { gate: true, email: false, supabase: { google: false } };
    const r = await call(cron, mkReq({ url: "/api/cron-selfcheck", auth: "" }));
    const d = r.json(); assert.equal(d.ok, false);
    assert.ok(d.problems.some((p) => p.includes("Google login is off")) && d.problems.some((p) => p.includes("Email is off")), r.b);
    assert.ok(fetches.some((f) => f.url.includes("resend.com") && f.body.subject.includes("self-check")));
  });
  await t("self-check: quiet when everything is on", async () => {
    FAKE_CFG = { gate: true, email: true, supabase: { google: true } };
    const r = await call(cron, mkReq({ url: "/api/cron-selfcheck", auth: "" }));
    const d = r.json(); assert.equal(d.ok, true, r.b); assert.equal(d.score, 95);
    assert.ok(!fetches.some((f) => f.url.includes("resend.com")));
  });

  const cfg = require(path.join(ROOT, "api", "config.js"));
  await t("config: gate on with Google and email, no prices, public keys only", async () => {
    const r = mkRes(); cfg({ method: "GET" }, r); const d = JSON.parse(r.b);
    assert.equal(d.gate, true); assert.equal(d.supabase.google, true); assert.equal(d.email, true); assert.equal(d.accounts, true);
    assert.equal(d.paywall, undefined); assert.equal(d.prices, undefined); assert.match(d.supabase.key, /^sb_publishable_/);
    assert.ok(!r.b.includes("sb_secret") && !r.b.includes("re_test"));
  });
  await t("config: with no Google and no email the whole report is open (gate off)", async () => {
    const keep = { ...process.env }; delete process.env.RESEND_API_KEY; delete process.env.LOGIN_GOOGLE;
    const r = mkRes(); cfg({ method: "GET" }, r); Object.assign(process.env, keep);
    assert.equal(JSON.parse(r.b).gate, false);
  });
  console.log(`\n${n} account tests passed`);
})().catch((e) => { console.error(e); process.exit(1); });
