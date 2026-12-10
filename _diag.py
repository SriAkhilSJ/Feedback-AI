import json
import pathlib
import urllib.error
import urllib.request

ROOT = pathlib.Path(".")
env = {}
for line in (ROOT / "frontend/.env").read_text(encoding="utf-8").splitlines():
    line = line.strip()
    if line.startswith("VITE_") and "=" in line:
        k, v = line.split("=", 1)
        env[k.strip()] = v.strip().strip('"')

SUPABASE = env["VITE_SUPABASE_URL"].rstrip("/")
ANON = env["VITE_SUPABASE_ANON_KEY"]
API = "https://feedback-ai-api-c2na.onrender.com"
EMAIL = "sriakhilsj123@gmail.com"
PASSWORD = "9880092867Vj$"


def call(url, method="GET", body=None, headers=None):
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            raw = response.read().decode()
            return response.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode()[:200]


print("health:", call(f"{API}/health"))

status, payload = call(
    f"{SUPABASE}/auth/v1/token?grant_type=password",
    method="POST",
    body={"email": EMAIL, "password": PASSWORD},
    headers={"apikey": ANON, "Content-Type": "application/json"},
)
if status != 200:
    raise SystemExit(f"sign-in failed: {status} {payload}")

token = payload["access_token"]
auth = {"Authorization": f"Bearer {token}", "apikey": ANON}

print("workspaces:", call(f"{API}/api/workspaces", headers=auth))

status, workspaces = call(f"{API}/api/workspaces", headers=auth)
# call() re-parses; fetch again cleanly
status, workspaces = call(f"{API}/api/workspaces", headers=auth)
if isinstance(workspaces, list):
    for workspace in workspaces:
        print("workspace:", workspace.get("id"), workspace.get("name"), workspace.get("role"))
    target = workspaces[0]
    headers = dict(auth)
    headers["X-Workspace-Id"] = target["id"]
    status, dashboard = call(f"{API}/api/dashboard", headers=headers)
    print("dashboard status:", status)
    if isinstance(dashboard, dict):
        print(
            "runId:",
            dashboard.get("runId"),
            "startedAt:",
            dashboard.get("startedAt"),
            "finishedAt:",
            dashboard.get("finishedAt"),
            "empty:",
            dashboard.get("empty"),
        )
        print("message:", dashboard.get("message"))
        print("counts:", dashboard.get("counts"))
