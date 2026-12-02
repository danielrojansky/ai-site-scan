"""The fake Supabase client that the browser tests put in the page."""
FAKE_SB = r"""
const KEY = "sb-fake-auth-token";  /* same pattern as the real key: sb-<project>-auth-token */
let listeners = [];
function load(){ try { return JSON.parse(localStorage.getItem(KEY) || "null"); } catch { return null; } }
function emit(ev, s){ listeners.forEach(f => f(ev, s)); }
window.supabase = { createClient };
function createClient(){
  return { auth: {
    async getSession(){ return {data: {session: load()}}; },
    onAuthStateChange(f){ listeners.push(f); return {data: {subscription: {unsubscribe(){}}}}; },
    async signInWithOtp({email}){ window.__otpTo = email; return {error: null}; },
    async verifyOtp({email, token}){ if(token !== "123456") return {data: {}, error: {message: "bad"}}; const s = {access_token: "tok-" + email, user: {email}}; localStorage.setItem(KEY, JSON.stringify(s)); emit("SIGNED_IN", s); return {data: {session: s}, error: null}; },
    async signOut(){ localStorage.removeItem(KEY); emit("SIGNED_OUT", null); return {error: null}; },
    async signInWithOAuth(){ return {error: null}; }
  }};
}
"""
