"""Build a closed rectangular blank from a scaled surface scan in Blender."""
import argparse
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector


def edge_path(edges, axis):
    around = {}
    for edge in edges:
        a, b = edge.verts
        around.setdefault(a, []).append(b)
        around.setdefault(b, []).append(a)
    ends = [v for v, neighbors in around.items() if len(neighbors) == 1]
    if len(ends) != 2 or any(len(group) > 2 for group in around.values()):
        raise ValueError("The cut face has multiple outlines or branches. Check the scan and crop.")
    current = min(ends, key=lambda v: v.co[1 - axis])
    previous = None
    path = []
    while current is not None:
        path.append(current)
        following = next((v for v in around[current] if v != previous), None)
        previous, current = current, following
    if len(path) != len(edges) + 1:
        raise ValueError("Extra outline on a cut face. Check the scan for stray geometry.")
    return path


def close_surface(bm, bounds, backing, deepest, mat_index):
    limits = [(0, bounds[0]), (0, bounds[1]), (1, bounds[2]), (1, bounds[3])]
    for i, (axis, limit) in enumerate(limits):
        point = Vector((0, 0, 0))
        normal = point.copy()
        point[axis] = limit
        normal[axis] = 1 if i % 2 == 0 else -1
        bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], dist=1e-9,
                               plane_co=point, plane_no=normal, clear_inner=True)
    for edge in list(bm.edges):
        if not edge.link_faces:
            bm.edges.remove(edge)
    for vertex in list(bm.verts):
        if not vertex.link_edges:
            bm.verts.remove(vertex)
    if not bm.faces:
        raise ValueError("No scan surface falls within the specified bounds.")
    z_min = min(v.co.z for v in bm.verts)
    floor = (z_min if deepest is None else deepest) - backing
    if floor >= z_min - 1e-7:
        raise ValueError("The chosen base plane intersects the scan. Check the reference point and stock bounds.")
    border = {e for e in bm.edges if e.is_boundary}
    paths = []
    used = set()
    for axis, limit in limits:
        edges = {e for e in border if all(abs(v.co[axis] - limit) < 2e-7 for v in e.verts)}
        path = edge_path(edges, axis)
        paths.append(path)
        used.update(edges)
    if border != used:
        raise ValueError("The scan has an open edge inside the crop. Inspect that area first.")
    corners = {}
    for (axis, limit), path in zip(limits, paths):
        for vertex in path:
            vertex.co[axis] = limit
        ends = []
        for vertex in (path[0], path[-1]):
            if vertex not in corners:
                corners[vertex] = bm.verts.new((vertex.co.x, vertex.co.y, floor))
            ends.append(corners[vertex])
        wall = bm.faces.new([*path, ends[1], ends[0]])
        wall.material_index = mat_index
    if len(corners) != 4:
        raise ValueError("The four cut faces must meet at four shared corners.")
    verts = list(corners.values())
    cx, cy = (bounds[0] + bounds[1]) / 2, (bounds[2] + bounds[3]) / 2
    verts.sort(key=lambda v: math.atan2(v.co.y - cy, v.co.x - cx))
    bm.faces.new(verts).material_index = mat_index
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3], ngon_method='EAR_CLIP')
    if not all(e.is_manifold and e.is_contiguous for e in bm.edges) or bm.calc_volume(signed=True) <= 0:
        raise ValueError("The blank must form a consistently oriented closed solid.")
    for vertex in bm.verts:
        vertex.co.z -= floor
    return floor


def main(args):
    output = args.output.resolve()
    if output.suffix.lower() != ".blend" or output.exists():
        raise ValueError("Choose an unused .blend filename in the working directory.")
    xmin, xmax, ymin, ymax = args.stock_mm
    if xmin >= xmax or ymin >= ymax or args.backing_mm <= 0:
        raise ValueError("Invalid stock bounds or backing thickness.")
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    if args.object:
        meshes = [o for o in meshes if o.name == args.object]
    if len(meshes) != 1:
        raise ValueError("Select exactly one scan mesh. Use --object to specify its name.")
    obj = meshes[0]
    deps = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(deps), preserve_all_data_layers=True, depsgraph=deps)
    world = obj.matrix_world.copy()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.transform(world)
    mat = bpy.data.materials.new("Cut faces")
    mat.diffuse_color = (.42, .43, .45, 1)
    mesh.materials.append(mat)
    floor = close_surface(bm, [v / 1000 for v in args.stock_mm], args.backing_mm / 1000,
                          None if args.deepest_z_mm is None else args.deepest_z_mm / 1000,
                          len(mesh.materials) - 1)
    bm.to_mesh(mesh)
    bm.free()
    obj.modifiers.clear()
    obj.parent = None
    obj.constraints.clear()
    obj.animation_data_clear()
    obj.matrix_world = Matrix.Identity(4)
    obj.data = mesh
    for other in list(bpy.data.objects):
        if other != obj:
            bpy.data.objects.remove(other, do_unlink=True)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0
    bpy.ops.file.pack_all()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True)
    print(f"Saved blank. Original base elevation (mm): {floor * 1000:.5f}")


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("output", type=Path)
parser.add_argument("--stock-mm", metavar=("XMIN", "XMAX", "YMIN", "YMAX"), type=float, nargs=4, required=True)
parser.add_argument("--backing-mm", default=1.5, type=float)
parser.add_argument("--deepest-z-mm", type=float)
parser.add_argument("--object")
main(parser.parse_args(sys.argv[sys.argv.index("--") + 1:]))
