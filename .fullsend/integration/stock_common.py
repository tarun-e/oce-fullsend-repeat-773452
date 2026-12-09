import json
import os
import re
import subprocess
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

repo = "tarun-e/oce-fullsend-repeat-773452"
root = Path(os.environ["GITHUB_WORKSPACE"])
state = Path(os.environ["RUNNER_TEMP"])
coder = "fullsend-ai-coder[bot]"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def http(url, headers, payload=None):
    request = Request(url, headers={"Accept": "application/json", **headers},
                      data=json.dumps(payload).encode() if payload is not None else None)
    if payload is not None:
        request.add_header("Content-Type", "application/json")
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def github(path, payload=None):
    return http("https://api.github.com/repos/" + repo + path,
                {"Authorization": "Bearer " + os.environ["GH_TOKEN"]}, payload)


def issue_context(number):
    issue = github(f"/issues/{number}")
    require(issue["state"] == "open" and "pull_request" not in issue and
            any(l["name"] == "ready-to-code" for l in issue["labels"]), "issue is not authorized")
    return issue


def branch_for(number):
    return f"fullsend/issue-{int(number)}"


def current_pr(number):
    pr = github(f"/pulls/{number}")
    require(pr["state"] == "open" and pr["draft"] and pr["base"]["ref"] == "main"
            and pr["head"]["repo"]["full_name"] == repo and pr["user"]["login"] == coder,
            "expected an open coder draft in this repository")
    match = re.fullmatch(r"fullsend/issue-([1-9][0-9]*)", pr["head"]["ref"])
    require(match, "unexpected work branch")
    return pr, int(match[1])


def verified_diff(base, head):
    require(all(re.fullmatch(r"[0-9a-f]{40}", s) for s in (base, head)), "invalid commit")
    change = github(f"/compare/{base}...{head}")
    require(change["status"] == "ahead" and change["merge_base_commit"]["sha"] == base
            and 0 < change["ahead_by"] == len(change["commits"]) <= 100
            and change["commits"][-1]["sha"] == head, "unverified commit range")
    files = change["files"]
    require(0 < len(files) < 300, "incomplete file list")
    for f in files:
        for name in (f["filename"], f.get("previous_filename", f["filename"])):
            require(name.split("/")[0] not in {".github", ".fullsend", ".gitmodules"}, "automation change requires human review")
        require("patch" in f and len(f["patch"].splitlines()) >= f["changes"], "incomplete text diff")
    patch = json.dumps([{k:f[k] for k in ("filename","status","patch")} for f in files])
    require(len(patch.encode()) <= 160000, "diff exceeds agent input budget")
    return patch


def grant_for(labeler):
    permission = github("/collaborators/" + quote(labeler, safe="") + "/permission")
    require(permission["permission"] in {"admin","maintain","write"}, "labeler needs repository write access")
