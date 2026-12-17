"""Publish ThoughtBridge to a FREE static Hugging Face Space.

Token is read only from HF_TOKEN. Never printed, never written to disk.
"""
from __future__ import annotations

import os
from huggingface_hub import HfApi

token = os.environ.get("HF_TOKEN")
if not token:
    raise SystemExit("HF_TOKEN not set")

api = HfApi(token=token)
space_id = "xworazmi/thoughtbridge"

api.create_repo(repo_id=space_id, repo_type="space", exist_ok=True, space_sdk="static")
print("space ready:", space_id)

uploads = [
    ("docs/hf_static/index.html", "index.html"),
    ("docs/hf_space_readme.md", "README.md"),
    ("assets/preview.svg", "preview.svg"),
]
for local, remote in uploads:
    api.upload_file(
        path_or_fileobj=local,
        path_in_repo=remote,
        repo_id=space_id,
        repo_type="space",
        commit_message=f"Add {remote}",
    )
    print("uploaded:", remote)

info = api.repo_info(repo_id=space_id, repo_type="space")
siblings = getattr(info, "siblings", None) or []
print("space url: https://huggingface.co/spaces/" + space_id)
print("files:", sorted(s.rfilename for s in siblings))
