import base64,json,os
from pathlib import Path
from urllib.request import Request,urlopen

repo="tarun-e/oce-fullsend-repeat-773452"
branch="docs/repeat-1"
addition="\n## Repeatability test\n\nFullsend dispatches coding and review to separate OCE agents on OpenShift.\n"
state=Path("/work/poc")
def http(url,headers,payload=None):
    req=Request(url,headers={"Accept":"application/json",**headers},data=None if payload is None else json.dumps(payload).encode())
    if payload is not None: req.add_header("Content-Type","application/json")
    with urlopen(req,timeout=25) as response: return json.load(response)
def github(path,payload=None):
    return http("https://api.github.com/repos/"+repo+path,{"Authorization":"Bearer "+(state/"app.key").read_text()},payload)
def readme(ref):
    return base64.b64decode(github("/contents/README.md?ref="+ref)["content"])
def verify(base,head):
    change=github("/compare/"+base+"..."+head)
    assert len(change["commits"])==1 and change["commits"][0]["sha"]==head
    assert [p["sha"] for p in change["commits"][0]["parents"]]==[base]
    assert [f["filename"] for f in change["files"]]==["README.md"]
    assert readme(base)+addition.encode()==readme(head)
    return change["files"][0]["patch"]
