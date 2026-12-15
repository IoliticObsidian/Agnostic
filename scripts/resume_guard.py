#!/usr/bin/env python3
"""Lossless continuation of unresolved work. No domain assumptions or external actions."""
import argparse
import hashlib
import json
from pathlib import Path

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()

def indexed(rows):
    result={}
    for row in rows:
        key=row["record_id"]
        if not isinstance(key,str) or not key.strip() or key in result:
            raise ValueError("missing or duplicate work identity")
        result[key]=row
    return result

def reconcile(previous, incoming):
    """Preserve earlier records; conflicting observations require explicit review."""
    old=indexed(previous)
    new=indexed(incoming)
    merged={**new,**old}
    conflicts=[{"record_id":k,"previous":old[k],"incoming":new[k]}
               for k in sorted(old.keys() & new.keys()) if old[k]!=new[k]]
    return {"pending":[merged[k] for k in sorted(merged)],
            "retained_missing":sorted(old.keys()-new.keys()),
            "added":sorted(new.keys()-old.keys()),
            "conflicts":conflicts,
            "previous_sha256":digest(previous),"incoming_sha256":digest(incoming)}

def authorize_restart(pending, dispositions, *, task_id=None, contract_sha256=None,
                      verified_receipts=None):
    """Fail closed without host-owned, independently verified receipts.

    The execution host must supply the canonical task/contract and trusted receipt
    register. A model-supplied register is not independent verification.
    This function checks binding and completeness, not verifier authenticity.
    """
    if not isinstance(task_id,str) or not task_id.strip():
        raise ValueError("restart blocked: missing canonical task")
    if not isinstance(contract_sha256,str) or len(contract_sha256)!=64 or any(c not in "0123456789abcdef" for c in contract_sha256):
        raise ValueError("restart blocked: missing contract digest")
    if not isinstance(verified_receipts,dict):
        raise ValueError("restart blocked: missing trusted receipt register")
    records=indexed(pending)
    if set(dispositions)!=set(records):
        raise ValueError("restart blocked: incomplete or unexpected dispositions")
    for key,d in dispositions.items():
        if d.get("decision") not in {"QUALIFIED","REJECT","DUPLICATE","CLOSED","COMPLETED","CANCELLED","SUPERSEDED"} or not str(d.get("reason") or "").strip() or not str(d.get("evidence_ref") or "").strip():
            raise ValueError("restart blocked: unresolved or unsupported disposition "+key)
        r=verified_receipts.get(key,{})
        if not (r.get("verdict")=="PASS" and r.get("task_id")==task_id
                and r.get("contract_sha256")==contract_sha256
                and r.get("record_sha256")==digest(records[key])
                and r.get("disposition_sha256")==digest(d)
                and r.get("evidence_ref")==d["evidence_ref"]
                and isinstance(r.get("actor_id"),str) and r["actor_id"].strip()
                and isinstance(r.get("verifier_id"),str) and r["verifier_id"].strip()
                and r["actor_id"]!=r["verifier_id"]):
            raise ValueError("restart blocked: missing, stale or unverified receipt "+key)
    return True

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--previous",required=True)
    p.add_argument("--incoming",required=True)
    p.add_argument("--out",required=True)
    a=p.parse_args()
    result=reconcile(json.loads(Path(a.previous).read_text()),json.loads(Path(a.incoming).read_text()))
    out=Path(a.out);tmp=out.with_suffix(out.suffix+".tmp")
    tmp.write_text(json.dumps(result,indent=2)+"\n");tmp.replace(out)
    print("pending",len(result["pending"]),"retained_missing",len(result["retained_missing"]),"added",len(result["added"]))
if __name__=="__main__":
    main()
