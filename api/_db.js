// Supabase helpers for the account, admin and email functions. The underscore keeps Vercel from making it an endpoint.
// SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY are public (the page uses them too).
// SUPABASE_SECRET_KEY is secret: it bypasses row security, so only server code uses it.

const { createClient } = require("@supabase/supabase-js");
const { env } = require("./_lib");

const SUPABASE_URL = () => env("SUPABASE_URL", "https://rhbhkeuvftqwjjoyzseh.supabase.co");
const SUPABASE_PUBLISHABLE_KEY = () => env("SUPABASE_PUBLISHABLE_KEY", "sb_publishable_u1fOBzszAheUn_atnjFr2Q_9iAHbICs");
const dbReady = () => !!env("SUPABASE_SECRET_KEY");

let admin = null;
function db() {
  if (!admin) admin = createClient(SUPABASE_URL(), env("SUPABASE_SECRET_KEY"), { auth: { persistSession: false, autoRefreshToken: false } });
  return admin;
}

// The signed-in user from "Authorization: Bearer <Supabase access token>", or null.
async function userFrom(req) {
  const h = String(req.headers.authorization || "");
  const token = h.startsWith("Bearer ") ? h.slice(7).trim() : "";
  if (!token || token.length > 4000) return null;
  try {
    const { data, error } = await db().auth.getUser(token);
    if (error || !data || !data.user || !data.user.email) return null;
    return data.user;
  } catch {
    return null;
  }
}

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

module.exports = { db, dbReady, userFrom, SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY, UUID };
