"""scan_log tests: the scan API logs each answer for the admin panel. Fake Supabase. Run: python3 tests/test_scanlog.py [ROOT]"""
import json, os, sys, threading, time, urllib.error, urllib.request
from http.server import ThreadingHTTPServer
ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT + "/api")
os.environ["SUPABASE_SECRET_KEY"] = "sb_secret_test"
import scan as S
S.validate_public_url = lambda url: (True, None)
calls = []
real_open = urllib.request.urlopen
class R:
    def __init__(s, b=b"[]"): s.b = b
    def read(s): return s.b
def fake_open(req, timeout=None):
    u = req.full_url if hasattr(req, "full_url") else req
    if "supabase.co" in u:
        body = json.loads(req.data) if req.data else None
        calls.append((u, body, dict(req.header_items())))
        if u.endswith("/auth/v1/user"): return R(json.dumps({"id": "11111111-1111-4111-8111-111111111111"}).encode())
        if "score_benchmark" in u: return R(b'[{"n":0,"below":0}]')
        return R()
    return real_open(req, timeout=timeout)
urllib.request.urlopen = fake_open
S.scan = lambda url: {"url": url, "score": 61, "duration_ms": 1234, "timings": {"engine_ms": 1}, "actions": [], "error": None, "ai_view": {"ok": True}}
srv = ThreadingHTTPServer(("127.0.0.1", 0), S.handler); port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
def get(path, auth=None):
    h = {"x-vercel-ip-country": "IL", "x-forwarded-for": "1.2.3.4"}
    if auth: h["Authorization"] = auth
    r = real_open(urllib.request.Request(f"http://127.0.0.1:{port}{path}", headers=h), timeout=10)
    out = json.loads(r.read()); import time; time.sleep(0.3); return out
d = get("/api/scan?url=www.Example.com")
d2 = get("/api/scan?url=www.Example.com", auth="Bearer tok")
logs = [c for c in calls if c[0].endswith("/rest/v1/scan_log")]
assert len(logs) == 2, calls
a, b = logs[0][1][0], logs[1][1][0]
assert a["host"] == "example.com" and a["score"] == 61 and a["cached"] is False and a["country"] == "IL" and a["user_id"] is None, a
assert a["visitor"] and len(a["visitor"]) == 16 and "1.2.3.4" not in json.dumps(a)
assert b["cached"] is True and b["user_id"] == "11111111-1111-4111-8111-111111111111", b
# failure path logs 502
def boom(url): raise S.ScanError("Could not reach the site")
S.scan = boom
try: get("/api/scan?url=down.example&fresh=1")
except urllib.error.HTTPError as e:
    assert e.code == 502; import time; time.sleep(0.3)
c = [c for c in calls if c[0].endswith("/rest/v1/scan_log")][-1][1][0]
assert c["status"] == 502 and c["fresh"] is True and c["score"] is None, c
# no secret: nothing logged, scan still works
os.environ.pop("SUPABASE_SECRET_KEY"); n = len(calls); S.scan = lambda url: {"url": url, "score": 1, "duration_ms": 1, "timings": {"engine_ms": 1}, "actions": [], "error": "x", "ai_view": {}}
get("/api/scan?url=nokey.example"); assert len(calls) == n
# our own server calls are not logged
os.environ["SUPABASE_SECRET_KEY"] = "sb_secret_test"; n = len([c for c in calls if c[0].endswith("/rest/v1/scan_log")])
req = urllib.request.Request(f"http://127.0.0.1:{port}/api/scan?url=self.example", headers={"X-Internal-Scan": "1"}); real_open(req, timeout=10).read(); time.sleep(0.3)
assert len([c for c in calls if c[0].endswith("/rest/v1/scan_log")]) == n
print("scan_log tests passed")
