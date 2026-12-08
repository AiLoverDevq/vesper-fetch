#!/usr/bin/env python3
import json, os, pathlib
root=pathlib.Path(__file__).resolve().parents[1]
data=json.loads(pathlib.Path(os.environ["RESULT_JSON"]).read_text())
mode=os.environ["MODE"]; dest=os.environ["DESTINATION"]; name=os.environ["FILENAME"]
tool=os.environ.get("TOOL",""); version=os.environ.get("VERSION","")
run=os.environ["GITHUB_RUN_ID"]; sha=data["sha256"]; size=data["bytes"]
index_path=root/"metadata"/"index.json"; index=json.loads(index_path.read_text())
if size <= 80*1024*1024:
    rel=pathlib.PurePosixPath("downloads")/dest
    target=root/str(rel); target.parent.mkdir(parents=True,exist_ok=True)
    if target.exists(): raise SystemExit("Destination already exists; choose another path")
    pathlib.Path(data["path"]).replace(target)
    storage="git"
    url=f"https://raw.githubusercontent.com/{os.environ['GITHUB_REPOSITORY']}/{os.environ['GITHUB_REF_NAME']}/{rel.as_posix()}"
    stored_path=rel.as_posix()
else:
    storage="release"; url=os.environ["ASSET_URL"]; stored_path=""
item={"id":run,"name":name,"mode":mode,"tool":tool or None,"version":version or None,
      "path":dest,"stored_path":stored_path,"storage":storage,"bytes":size,
      "sha256":sha,"source_url":os.environ.get("SOURCE_URL",""),
      "download_url":url,"created_at":os.environ.get("GITHUB_RUN_NUMBER","")}
index["items"]=[x for x in index.get("items",[]) if x.get("id")!=run]
index["items"].insert(0,item); index["items"]=index["items"][:500]
index_path.write_text(json.dumps(index,indent=2)+"\n")
print(json.dumps(item))
