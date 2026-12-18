"""Create the GitHub repo using credentials from Windows Credential Manager.

The token is read via Git Credential Manager into memory only:
it is never printed, never written to disk, never placed in .git/config.
"""
from __future__ import annotations

import json
import subprocess
import urllib.error
import urllib.request

REPO_NAME = "thoughtbridge"
OWNER = "kharazmi-mohammadreza"
DESCRIPTION = (
    "Turn scattered, incomplete, multilingual thoughts into structured, "
    "provider-portable prompts. Bilingual EN/FA Gradio app."
)


def read_credentials() -> tuple[str, str]:
    proc = subprocess.run(
        ["git-credential-manager", "get"],
        input="protocol=https\nhost=github.com\n\n",
        capture_output=True,
        text=True,
        timeout=60,
    )
    if proc.returncode != 0:
        raise SystemExit(f"GCM get failed rc={proc.returncode}: {proc.stderr[:300]}")
    fields = {}
    for line in proc.stdout.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            fields[k.strip()] = v.strip()
    user = fields.get("username", "")
    secret = fields.get("password", "")
    if not secret:
        raise SystemExit("no password/token returned by GCM")
    return user, secret


def api(method: str, path: str, token: str, payload: dict | None = None):
    url = "https://api.github.com" + path
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    if data:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return resp.status, json.loads(resp.read().decode() or "{}")
    except urllib.error.HTTPError as exc:
        body = exc.read().decode(errors="replace")
        return exc.code, {"error": body[:400]}


user, token = read_credentials()
print("GCM user:", user, "| token length:", len(token))

status, me = api("GET", "/user", token)
print("GET /user ->", status, "| login:", me.get("login"))

status, repo = api(
    "POST",
    "/user/repos",
    token,
    {
        "name": REPO_NAME,
        "description": DESCRIPTION,
        "private": False,
        "has_issues": True,
        "has_wiki": False,
        "has_projects": False,
        "auto_init": False,
    },
)
if status == 201:
    print("repo created:", repo.get("html_url"))
elif status == 422:
    print("repo already exists (or name taken):", repo.get("error", "")[:200])
    status2, repo2 = api("GET", f"/repos/{OWNER}/{REPO_NAME}", token)
    print("GET existing repo ->", status2, repo2.get("html_url"))
else:
    print("create failed:", status, repo.get("error", "")[:400])
