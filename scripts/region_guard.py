"""Read-only Blender audit: compare vertex positions to a frozen allow-list on a single mesh."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np


def require(ok, why):
    if not ok:
        raise ValueError(why)


def stamp(mesh):
    h = hashlib.sha256()
    for seq, prop, dim in [(mesh.edges, "vertices", 2), (mesh.polygons, "loop_start", 1),
                           (mesh.loops, "vertex_index", 1)]:
        a = np.empty(len(seq) * dim, dtype="<i4")
        if len(a):
            seq.foreach_get(prop, a)
        h.update(len(a).to_bytes(8, "little"))
        h.update(a)
    return h.hexdigest()


def selection(obj, group, indices, size):
    if group:
        vg = obj.vertex_groups.get(group)
        require(vg is not None, "Unknown group: " + group)
        ids = [v.index for v in obj.data.vertices
               if any(w.group == vg.index and w.weight > 0 for w in v.groups)]
    else:
        ids = json.loads(indices.read_text(encoding="utf-8-sig"))
    require(isinstance(ids, list) and all(type(i) is int and 0 <= i < size for i in ids),
            "Use a JSON array of zero-based vertex indices")
    require(0 < len(ids) < size and len(set(ids)) == len(ids),
            "Allow-list must be a nonempty unique proper subset of the mesh")
    mask = np.zeros(size, dtype=np.bool_)
    mask[ids] = True
    return mask


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["freeze", "test"])
    p.add_argument("--expect", type=Path, required=True)
    p.add_argument("--object", required=True)
    p.add_argument("--key", help="Exact shape-key name. Omit to read the reference shape or base mesh.")
    p.add_argument("--reference", required=True, type=Path)
    cut = p.add_mutually_exclusive_group()
    cut.add_argument("--allow-group")
    cut.add_argument("--allow-indices", type=Path)
    p.add_argument("--mm-per-unit", type=float)
    p.add_argument("--tol-mm", type=float)
    p.add_argument("--out", type=Path)
    a = p.parse_args(sys.argv[sys.argv.index("--")+1:])
    require(bpy.app.background and bpy.data.filepath and Path(bpy.data.filepath).samefile(a.expect),
            "Open the expected .blend in a background process")
    require(a.reference.suffix.lower() == ".npz", "Reference must be a local .npz")
    scene = bpy.context.scene
    obj = scene.objects.get(a.object)
    require(obj and obj.type == "MESH" and obj.mode == "OBJECT", "Use a mesh in object mode in the current scene")
    require(sum(o.name == obj.name for o in scene.objects) == 1, "Ambiguous object name")
    m = obj.data
    shape = None
    if m.shape_keys:
        shape = m.shape_keys.key_blocks.get(a.key) if a.key else m.shape_keys.reference_key
    require(not a.key or shape is not None, "Shape key not found")
    n = len(m.vertices)
    points = shape.data if shape else m.vertices
    require(len(points) == n and n > 1, "No comparable vertex array")
    co = np.empty(n*3, dtype=np.float32)
    points.foreach_get("co", co)
    xyz = co.reshape(n, 3).astype(np.float64)
    mat = np.array(obj.matrix_world, dtype=np.float64)
    units = scene.unit_settings
    scale = a.mm_per_unit if a.mm_per_unit is not None else units.scale_length * 1000
    require(units.system != "NONE" or a.mm_per_unit is not None, "Unitless file: specify measured --mm-per-unit")
    require(math.isfinite(scale) and scale > 0 and np.isfinite(xyz).all() and np.isfinite(mat).all()
            and np.linalg.matrix_rank(mat[:3, :3]) == 3, "Invalid scale, coordinates or transform")
    meta = dict(schema="region/1", blender=bpy.app.version_string, scene=scene.name,
                frame=scene.frame_current, subframe=scene.frame_subframe, object=obj.name,
                mesh=m.name, key=shape.name if shape else None, vertices=n, topology=stamp(m),
                mm_per_unit=scale, units=units.system, scale_length=units.scale_length)
    src = str(a.expect.resolve(strict=True))
    if a.action == "freeze":
        require((a.allow_group or a.allow_indices) and not a.out and a.tol_mm is None,
                "freeze needs --allow-group or --allow-indices and no --out/--tol-mm")
        mask = selection(obj, a.allow_group, a.allow_indices, n)
        doc = json.dumps(dict(meta=meta, source=src, group=a.allow_group), allow_nan=False)
        with a.reference.open("xb") as fp:
            np.savez(fp, meta=doc, xyz=xyz, mat=mat, mask=mask)
        print("FROZEN", n, "allowed", int(mask.sum()), "protected", int((~mask).sum()))
        return
    require(not a.allow_indices and not a.allow_group, "test uses only the frozen region")
    require(a.out and a.out.suffix.lower() == ".json" and not a.out.exists(), "Choose a NEW .json report")
    require(a.tol_mm is not None and math.isfinite(a.tol_mm) and a.tol_mm >= 0, "Specify non-negative --tol-mm")
    with np.load(a.reference, allow_pickle=False) as f:
        doc = json.loads(str(f["meta"].item()))
        dif = [k for k in meta if meta[k] != doc["meta"].get(k)]
        require(not dif, "Not comparable, revisit baseline: " + ", ".join(dif))
        base, old, mask = f["xyz"], f["mat"], f["mask"]
    require(base.shape == xyz.shape and old.shape == mat.shape and np.isfinite(base).all()
            and np.isfinite(old).all() and mask.shape == (n,) and mask.dtype == np.bool_
            and mask.any() and not mask.all(), "Invalid baseline arrays")
    group_drift = False
    if doc["group"]:
        try:
            group_drift = not np.array_equal(selection(obj, doc["group"], None, n), mask)
        except ValueError:
            group_drift = True
    # Compare local edits in the baseline metric and world movement separately.
    local = (xyz - base) @ old[:3, :3].T
    world = xyz @ mat[:3, :3].T + mat[:3, 3] - (base @ old[:3, :3].T + old[:3, 3])
    distance = np.maximum(np.linalg.norm(local, axis=1), np.linalg.norm(world, axis=1))*scale
    require(np.isfinite(distance).all(), "Non-finite displacement")
    def stats(sel):
        ids = np.flatnonzero(sel & (distance > a.tol_mm))
        worst = ids[np.argsort(-distance[ids])[:10]]
        return dict(size=int(sel.sum()), over=len(ids), max_mm=float(distance[sel].max()),
                    top_ids=[int(i) for i in worst])
    inside, outside = stats(mask), stats(~mask)
    transform_changed = not np.array_equal(old, mat)
    ok = not outside["over"] and not group_drift and not transform_changed
    result = dict(before=doc["source"], after=src, context=meta, tolerance_mm=a.tol_mm,
                  allow_group=doc["group"], mask_changed=group_drift, transform_changed=transform_changed,
                  inside=inside, outside=outside, protected_ok=ok)
    with a.out.open("x", encoding="utf-8") as fp:
        json.dump(result, fp, indent=2, ensure_ascii=False, allow_nan=False)
    print("REGION", "PASS" if ok else "FAIL", "outside", outside["over"], "max_mm", outside["max_mm"])
    if not ok:
        raise RuntimeError("Protected positions, mask membership or object transform changed. See report.")


if __name__ == "__main__":
    main()
