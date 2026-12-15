import json, pathlib, subprocess
root=pathlib.Path(__file__).resolve().parents[1]
manifest=json.loads((root/"config/upstreams.lock.json").read_text())
assert manifest["schema"]==1 and len(manifest["upstreams"])==5
assert len({u["name"] for u in manifest["upstreams"]})==5
for u in manifest["upstreams"]:
    p=u["path"]
    entry=subprocess.check_output(["git","-C",str(root),"ls-tree","HEAD","--",p],text=True).split()
    assert entry[:3]==["160000","commit",u["commit"]], (p,entry)
    url=subprocess.check_output(["git","-C",str(root),"config","-f",".gitmodules","--get",f"submodule.{p}.url"],text=True).strip()
    assert url==u["repository"]+".git", (p,url)
    actual=subprocess.check_output(["git","-C",str(root/p),"rev-parse","HEAD"],text=True).strip()
    assert actual==u["commit"], (p,actual)
    print("PASS",u["name"],actual)
