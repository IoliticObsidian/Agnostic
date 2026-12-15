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
    """Retain omitted records and append new observations; no implicit closure."""
    old=indexed(previous)
    new=indexed(incoming)
    merged={**old,**new}
    return {"pending":[merged[k] for k in sorted(merged)],
            "retained_missing":sorted(old.keys()-new.keys()),
            "added":sorted(new.keys()-old.keys()),
            "previous_sha256":digest(previous),"incoming_sha256":digest(incoming)}

def authorize_restart(pending, dispositions):
    """A restart that replaces pending work requires explicit evidence for each ID.
    This checks structure only; evidence authenticity must be independently validated.
    """
    ids=set(indexed(pending))
    if set(dispositions)!=ids:
        raise ValueError("restart blocked: incomplete or unexpected dispositions")
    for key,d in dispositions.items():
        if d.get("decision") not in {"QUALIFIED","REJECT","DUPLICATE","CLOSED"} or not str(d.get("reason") or "").strip() or not str(d.get("evidence_ref") or "").strip():
            raise ValueError("restart blocked: unresolved or unsupported disposition "+key)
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
