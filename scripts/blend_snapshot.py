"""Blender background inventory. Never save a blend, evaluate modifiers or start a render."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys

import bpy
import numpy as np

SCHEMA = "local-blender-snapshot/1"


def factory():
    registered = {}
    for name in ["export_scene.gltf", "export_scene.fbx", "wm.obj_export", "import_scene.gltf"]:
        group, op = name.split(".")
        try:
            getattr(getattr(bpy.ops, group), op).get_rna_type()
            registered[name] = True
        except (RuntimeError, AttributeError, KeyError):
            registered[name] = False
    print("BLENDER_HOST=" + json.dumps(dict(
        executable=bpy.app.binary_path, version=bpy.app.version_string,
        python=sys.version.split()[0], numpy=np.__version__,
        default_engine=bpy.context.scene.render.engine, registered_not_export_test=registered)))


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()


def coords(items, field="co", n=3, dtype="<f4"):
    out = np.empty(len(items) * n, dtype=dtype)
    if len(items):
        items.foreach_get(field, out)
    return out.reshape(-1, n)


def binary(*arrays):
    h = hashlib.sha256()
    for array in arrays:
        h.update(struct.pack("<Q", array.nbytes))
        h.update(array)
    return h.hexdigest()


def matrix(m):
    return [list(r) for r in m]


def label(block):
    if block is None:
        return None
    return block.name_full + (" @ " + block.library.filepath if block.library else "")


def mesh_record(m):
    pos = coords(m.vertices)
    loops = coords(m.loops, "vertex_index", 1, "<i4")
    edges = coords(m.edges, "vertices", 2, "<i4")
    start = coords(m.polygons, "loop_start", 1, "<i4")
    mats = coords(m.polygons, "material_index", 1, "<i4")
    uv = {}
    for layer in m.uv_layers:
        if hasattr(layer, "uv"):
            values = coords(layer.uv, "vector", 2)
        else:
            values = coords(layer.data, "uv", 2)
        uv[layer.name] = dict(hash=binary(values), finite=bool(np.isfinite(values).all()))
    shapes = {}
    if m.shape_keys:
        for key in m.shape_keys.key_blocks:
            shapes[key.name] = dict(points=binary(coords(key.data)),
                                    relative=key.relative_key.name if key.relative_key else None,
                                    mask=key.vertex_group)
    # loop_triangles is a read-only tessellation cache, not a triangulation modifier.
    m.calc_loop_triangles()
    areas = coords(m.loop_triangles, "area", 1)
    result = dict(vertices=len(pos), edges=len(edges), polygons=len(start), triangles=len(areas),
                  zero_area=int(np.count_nonzero(areas == 0)), finite=bool(np.isfinite(pos).all()),
                  topology=binary(edges, start, loops), positions=binary(pos),
                  material_indices=binary(mats), uv=uv, active_uv=m.uv_layers.active_index,
                  shapes=shapes, custom_normals=bool(getattr(m, "has_custom_normals", False)))
    if hasattr(m, "corner_normals"):
        result["corner_normals"] = binary(coords(m.corner_normals, "vector"))
    return result


def deform_record(obj):
    h = hashlib.sha256()
    if obj.vertex_groups:
        for v in obj.data.vertices:
            for group, weight in sorted((g.group, g.weight) for g in v.groups):
                h.update(struct.pack("<IIf", v.index, group, weight))
    return h.hexdigest()


def socket_value(sock):
    value = getattr(sock, "default_value", None)
    if isinstance(value, bpy.types.ID):
        return label(value)
    if isinstance(value, (bool, int, str)) or value is None:
        return value
    if isinstance(value, float):
        return value if np.isfinite(value) else str(value)
    try:
        a = np.asarray(value, dtype=np.float64)
        return a.tolist() if np.isfinite(a).all() else "nonfinite"
    except (TypeError, ValueError, OverflowError):
        return type(value).__name__


def look_record(tree):
    """Stable signatures of common node settings, not shader equivalence."""
    if not tree:
        return {}
    nodes = {}
    attrs = ("operation", "blend_type", "interpolation", "projection", "extension",
             "space", "uv_map", "attribute_name", "data_type", "distribution",
             "is_active_output", "target", "mute", "use_clamp", "clamp_factor")
    for node in tree.nodes:
        values = {k: getattr(node, k) for k in attrs if hasattr(node, k)}
        values.update(kind=node.bl_idname, image=label(getattr(node, "image", None)),
                      group=label(getattr(node, "node_tree", None)),
                      inputs=[(s.identifier, socket_value(s)) for s in node.inputs],
                      outputs=[(s.identifier, socket_value(s)) for s in node.outputs])
        ramp = getattr(node, "color_ramp", None)
        if ramp:
            values["ramp"] = [ramp.color_mode, ramp.interpolation, ramp.hue_interpolation,
                              [(e.position, list(e.color)) for e in ramp.elements]]
        nodes[node.name] = digest(values)
    links = sorted((l.from_node.name, l.from_socket.identifier, l.to_node.name,
                    l.to_socket.identifier, l.is_muted) for l in tree.links)
    return dict(nodes=nodes, links=digest(links))


def look_snapshot(scene):
    mats = {}
    for m in bpy.data.materials:
        record = look_record(m.node_tree)
        record["surface"] = [list(m.diffuse_color), m.metallic, m.roughness,
                             m.use_backface_culling, getattr(m, "surface_render_method", None)]
        mats[label(m)] = record
    camera = scene.camera
    cam = None
    if camera and camera.type == "CAMERA":
        d = camera.data
        cam = dict(name=label(camera), world=matrix(camera.matrix_world), type=d.type,
                   lens=d.lens, sensor=[d.sensor_fit,d.sensor_width,d.sensor_height],
                   ortho=d.ortho_scale, shift=[d.shift_x,d.shift_y])
    vs, r = scene.view_settings, scene.render
    view = dict(camera=cam, engine=r.engine, world=label(scene.world),
                resolution=[r.resolution_x,r.resolution_y,r.resolution_percentage],
                color=[vs.view_transform, vs.look, vs.exposure, vs.gamma],
                unit=[scene.unit_settings.system,scene.unit_settings.scale_length])
    return dict(materials=mats,
                shader_groups={label(g): look_record(g) for g in bpy.data.node_groups
                               if g.bl_idname == "ShaderNodeTree"}, view=view)


def inspect(args):
    if not bpy.data.filepath or not bpy.app.background:
        raise ValueError("Supply the intended .blend before --python, in background mode.")
    path = Path(bpy.data.filepath).resolve(strict=True)
    if not path.samefile(Path(args.expect).resolve(strict=True)):
        raise ValueError("Loaded blend differs from --expect")
    out = Path(args.out)
    if out.suffix.lower() != ".json" or out.exists() or not out.parent.is_dir():
        raise ValueError("Choose a NEW .json in an existing directory")
    scene = bpy.context.scene
    obj_info, meshes, rigs = {}, {}, {}
    for obj in bpy.data.objects:
        name = label(obj)
        obj_info[name] = row = dict(type=obj.type, data=label(obj.data), parent=label(obj.parent),
                                   parent_bone=obj.parent_bone, parent_type=obj.parent_type,
                                   basis=matrix(obj.matrix_basis), parent_inverse=matrix(obj.matrix_parent_inverse),
                                   hide_render=obj.hide_render,
                                   materials=[label(s.material) for s in obj.material_slots],
                                   modifiers=[(m.name, m.type, m.show_render, m.show_viewport)
                                              for m in obj.modifiers])
        if obj.type == "MESH":
            key = label(obj.data)
            if key not in meshes:
                meshes[key] = mesh_record(obj.data)
            row["armatures"] = [label(m.object) for m in obj.modifiers if m.type == "ARMATURE"]
            if args.weights:
                row["group_order"] = [g.name for g in obj.vertex_groups]
                row["weights_by_index"] = deform_record(obj)
        if obj.type == "ARMATURE" and label(obj.data) not in rigs:
            bones = {b.name: [b.parent.name if b.parent else None, list(b.head_local),
                              list(b.tail_local), matrix(b.matrix_local), b.use_deform, b.use_connect]
                     for b in obj.data.bones}
            rigs[label(obj.data)] = dict(count=len(bones), rest={k:digest(v) for k,v in bones.items()})
    pics = {}
    for image in bpy.data.images:
        packed = bool(image.packed_file or len(image.packed_files))
        state = "packed" if packed else "not_file_or_unchecked"
        if not packed and image.source in {"FILE", "MOVIE"}:
            expanded = bpy.path.abspath(image.filepath, library=image.library)
            if expanded and os.path.isabs(expanded):
                state = "present" if os.path.isfile(expanded) else "missing"
            else:
                state = "unresolved"
        color = None if image.source == "VIEWER" else image.colorspace_settings.name
        pics[label(image)] = dict(path=image.filepath, source=image.source, state=state,
                                  colorspace=color, alpha=image.alpha_mode)
    summary = dict(objects=len(obj_info), unique_meshes=len(meshes),
                   triangles_base_unique=sum(r["triangles"] for r in meshes.values()),
                   zero_area=sum(r["zero_area"] for r in meshes.values()),
                   rigs=len(rigs), images=len(pics),
                   missing=[k for k, v in pics.items() if v["state"] in ("missing", "unresolved")],
                   unchecked=[k for k, v in pics.items() if v["state"] == "not_file_or_unchecked"],
                   nonfinite=[k for k,v in meshes.items() if not v["finite"] or
                              any(not u["finite"] for u in v["uv"].values())])
    payload = dict(schema=SCHEMA, source=str(path), blender=bpy.app.version_string,
                   frame=scene.frame_current, scene=scene.name, weights=args.weights,
                   summary=summary, objects=obj_info, meshes=meshes, rigs=rigs, images=pics)
    if args.look:
        payload.update(look_snapshot(scene))
    contents = json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False)
    with out.open("x", encoding="utf-8") as f:
        f.write(contents + "\n")
    print("BLEND_SNAPSHOT=" + json.dumps(summary))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--host", action="store_true")
    p.add_argument("--out")
    p.add_argument("--expect")
    p.add_argument("--weights", action="store_true")
    p.add_argument("--look", action="store_true", help="Audit common shader nodes, links and viewing context")
    options = p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if options.host:
        factory()
    elif options.out and options.expect:
        inspect(options)
    else:
        raise ValueError("Use --host, or --expect FILE --out NEW.json [--weights] [--look]")

