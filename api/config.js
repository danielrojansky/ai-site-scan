// Public settings for the page: GET /api/config
// Only public values (no secrets). Each feature turns on when its settings exist in Vercel:
//   google   <- SUPABASE_SECRET_KEY + LOGIN_GOOGLE=1 (Google login set up in Supabase)
//   email    <- RESEND_API_KEY + EMAIL_FROM
//   gate     <- google or email: the full report (every fix and the fix guide) needs a Google login
//               or an email address. With neither, the whole report is open, so the site never dead-ends.
//   posthog  <- PUBLIC_POSTHOG_KEY (+ PUBLIC_POSTHOG_HOST)
//   ads      <- GADS_ID (+ conversion labels)

const { env, send } = require("./_lib");
const { dbReady, SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY } = require("./_db");

module.exports = (req, res) => {
  const google = dbReady() && env("LOGIN_GOOGLE", "") === "1";
  const email = !!(env("RESEND_API_KEY") && env("EMAIL_FROM"));
  const cfg = {
    site: env("SITE_URL", "https://getaisitescan.com"),
    support: env("SUPPORT_EMAIL", "support@getaisitescan.com"),
    gate: google || email,
    accounts: dbReady(),
    supabase: { url: SUPABASE_URL(), key: SUPABASE_PUBLISHABLE_KEY(), google },
    email,
    posthog: env("PUBLIC_POSTHOG_KEY") ? { key: env("PUBLIC_POSTHOG_KEY"), host: env("PUBLIC_POSTHOG_HOST", "https://us.i.posthog.com") } : null,
    ads: env("GADS_ID")
      ? { id: env("GADS_ID"), lead: env("GADS_LEAD_LABEL"), scan: env("GADS_SCAN_LABEL") }
      : null,
  };
  send(res, 200, cfg, { "Cache-Control": "public, max-age=60, s-maxage=300" });
};
