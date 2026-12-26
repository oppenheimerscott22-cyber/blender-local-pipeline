"""Diff two Blender snapshots or two asset trees (folder/ZIP). No extraction or writes by default."""
import argparse
import hashlib
import json
from pathlib import Path
import stat
import sys
import zipfile


def snapshots(first, second):
    a,b = [json.loads(p.read_text(encoding="utf8")) for p in [first,second]]
    if any(r.get("schema")!="local-blender-snapshot/1" for r in [a,b]):
        raise ValueError("Expected two local-blender-snapshot/1 files.")
    if a["weights"] != b["weights"]:
        raise ValueError("Both inputs must use the same --weights setting.")
    if ("view" in a) != ("view" in b):
        raise ValueError("Both inputs must use the same --look setting.")
    sections = ["objects","meshes","rigs","images"]
    if "view" in a:
        sections.extend(["materials", "shader_groups"])
    changes, subitems = {}, {}
    for section in sections:
        x,y = a[section],b[section]
        diff = {}
        for k in sorted(x.keys() & y.keys()):
            fields = [f for f in sorted(x[k].keys() | y[k].keys()) if x[k].get(f)!=y[k].get(f)]
            if fields:
                diff[k] = fields
                for field in fields:
                    old, new = x[k].get(field), y[k].get(field)
                    if isinstance(old, dict) and isinstance(new, dict):
                        subitems.setdefault(section, {}).setdefault(k, {})[field] = dict(
                            added=sorted(new.keys()-old.keys()), removed=sorted(old.keys()-new.keys()),
                            changed=sorted(z for z in old.keys() & new.keys() if old[z]!=new[z]))
        changes[section] = dict(added=sorted(y.keys()-x.keys()),removed=sorted(x.keys()-y.keys()),changed=diff)
    context = {f:[a[f], b[f]] for f in ("blender","scene","frame") if a[f]!=b[f]}
    if "view" in a:
        context.update({f:[a["view"].get(f), b["view"].get(f)] for f in a["view"].keys() | b["view"].keys()
                        if a["view"].get(f) != b["view"].get(f)})
    return dict(before=a["source"], after=b["source"], weights=a["weights"],
                context_changed=context, differences=changes, subitems=subitems,
                summary=[a["summary"],b["summary"]])


def is_link(p):
    info = p.lstat()
    return stat.S_ISLNK(info.st_mode) or (getattr(info, "st_file_attributes", 0) & 1024)


def manifest(path, strip, limit):
    hashes, seen = {}, set()
    total = 0
    def add(name,size,reader):
        nonlocal total
        parts = name.replace("\\","/").split("/")
        if len(parts)<=strip or any(v in ("", ".", "..") or ":" in v for v in parts):
            raise ValueError("Invalid path/strip count: " + name)
        key = "/".join(parts[strip:])
        if key.casefold() in seen:
            raise ValueError("Duplicate or ambiguous name: " + key)
        seen.add(key.casefold())
        if total + size > limit:
            raise ValueError("Asset tree exceeds configured uncompressed size limit.")
        h = hashlib.sha256()
        count = 0
        with reader() as stream:
            for chunk in iter(lambda: stream.read(1024*1024), b""):
                count += len(chunk)
                if count > size:
                    raise ValueError("File grew while hashing: " + key)
                h.update(chunk)
        if count!=size:
            raise ValueError("Size changed: " + key)
        total += count
        hashes[key] = h.hexdigest()

    def walk(folder):
        for p in folder.iterdir():
            if is_link(p):
                raise ValueError("Refusing linked path: " + str(p))
            if p.is_dir():
                walk(p)
            elif p.is_file():
                before = p.stat()
                add(p.relative_to(path).as_posix(), before.st_size, lambda: p.open("rb"))
                if before.st_mtime_ns!=p.stat().st_mtime_ns:
                    raise ValueError("File changed: " + str(p))
            else:
                raise ValueError("Unexpected entry: " + str(p))
    if is_link(path):
        raise ValueError("Select the real source, not a link: " + str(path))
    if path.is_dir():
        walk(path)
    else:
        with zipfile.ZipFile(path) as archive:
            for item in archive.infolist():
                if stat.S_ISLNK(item.external_attr >> 16):
                    raise ValueError("Archive contains links")
                if not item.is_dir():
                    add(item.filename,item.file_size,lambda:archive.open(item))
    if not hashes:
        raise ValueError("No files found: " + str(path))
    return hashes


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode",choices=["blend","assets"])
    ap.add_argument("a",type=Path)
    ap.add_argument("b",type=Path)
    ap.add_argument("--strip-a", type=int,default=0)
    ap.add_argument("--strip-b", type=int,default=0)
    ap.add_argument("--limit-mib", type=int,default=4096)
    ap.add_argument("--out",type=Path)
    ap.add_argument("--strict",action="store_true",help="Exit 2 on differences, including snapshot context.")
    args = ap.parse_args()
    if min(args.strip_a,args.strip_b)<0 or args.limit_mib<=0:
        ap.error("Invalid size or prefix count")
    if args.out and (args.out.suffix.lower()!=".json" or args.out.exists()):
        ap.error("Choose a NEW .json file.")
    if args.mode=="blend":
        if args.strip_a or args.strip_b:
            ap.error("Stripping is only for asset trees.")
        result = snapshots(args.a,args.b)
        delta = sum(len(names) for d in result["differences"].values() for names in d.values())
    else:
        x,y = [manifest(p,s,args.limit_mib*1024**2) for p,s in [(args.a,args.strip_a),(args.b,args.strip_b)]]
        changed = {k:[x[k],y[k]] for k in sorted(x.keys()&y.keys()) if x[k]!=y[k]}
        result = dict(before=str(args.a),after=str(args.b),count=[len(x),len(y)],
                      added=sorted(y.keys()-x.keys()),removed=sorted(x.keys()-y.keys()),changed=changed)
        delta = len(changed)+len(result["added"])+len(result["removed"])
    result["delta_count"] = delta
    blob=json.dumps(result,ensure_ascii=False,indent=2)
    if args.out:
        with args.out.open("x",encoding="utf8") as file:
            file.write(blob+"\n")
        print("delta_count =",delta,"context_changed =",bool(result.get("context_changed")),"report:",args.out)
    else:
        print(blob)
    if args.strict and (delta or result.get("context_changed")):
        return 2
    return 0


if __name__=="__main__":
    sys.exit(main())

