"""Blender background helper. See references/modeling.md for inputs and checks."""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt


def require(condition, message):
    if not condition:
        raise ValueError(message)


def make_tool(obj, material, vertices, faces, operation):
    mesh = bpy.data.meshes.new("Cutter")
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(material)
    mesh.update()
    cutter = bpy.data.objects.new("Cutter", mesh)
    bpy.context.collection.objects.link(cutter)
    modifier = obj.modifiers.new("Cut", "BOOLEAN")
    modifier.operation = operation
    modifier.solver = "EXACT"
    modifier.material_mode = "TRANSFER"
    modifier.object = cutter
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    bpy.data.objects.remove(cutter, do_unlink=True)
    bpy.data.meshes.remove(mesh)


def ring_solid(rings):
    count = len(rings[0])
    faces = [tuple(reversed(range(count)))]
    for level in range(len(rings) - 1):
        for i in range(count):
            j = (i + 1) % count
            a, b = level * count, (level + 1) * count
            faces.append((a+i, a+j, b+j, b+i))
    faces.append(tuple(range((len(rings)-1)*count, len(rings)*count)))
    return [point for ring in rings for point in ring], faces


def rounded_section(bounds, slopes, radius, shrink, z):
    left, right, bottom, top = bounds
    l, r, b, t = slopes
    left, right = left+l*z, right-r*z
    bottom, top = bottom+b*z, top-t*z
    radius -= shrink*z
    require(0 < 2*radius < min(right-left, top-bottom),
            "The corner radius and taper leave no valid cross-section.")
    corners = ((right-radius, top-radius, 0), (left+radius, top-radius, 90),
               (left+radius, bottom+radius, 180), (right-radius, bottom+radius, 270))
    outline = []
    for x, y, start in corners:
        for i in range(49):
            angle = math.radians(start + i*90/48)
            outline.append((x+radius*math.cos(angle), y+radius*math.sin(angle), z))
    return outline


def ray_tree(mesh):
    mesh.calc_loop_triangles()
    return BVHTree.FromPolygons([v.co.copy() for v in mesh.vertices],
                                [tri.vertices[:] for tri in mesh.loop_triangles],
                                all_triangles=True)


def xy_ring(x, y, radius, count=72):
    for i in range(count):
        angle = math.tau*(i+0.317)/count
        yield x+radius*math.cos(angle), y+radius*math.sin(angle)


def crossings(tree, x, y, high):
    z = high + .01
    result = []
    while z >= -.001:
        point = tree.ray_cast((x, y, z), (0, 0, -1), z+.002)[0]
        if point is None:
            break
        result.append(point.z)
        z = point.z-1e-6
    return result


def triangulate_base(bm, centers):
    """Triangulate the flat convex base with circular holes and keep the exact rim vertices."""
    base = [f for f in bm.faces if all(abs(v.co.z) < 1e-7 for v in f.verts)]
    require(base, "No flat base found.")
    material_index = base[0].material_index
    bmesh.ops.delete(bm, geom=base, context="FACES")
    edges = [e for e in bm.edges if e.is_boundary]
    verts = list({v for e in edges for v in e.verts})
    require(verts and all(abs(v.co.z) < 1e-7 for v in verts), "Found an open edge away from the base plane.")
    by_vert = {v: i for i,v in enumerate(verts)}
    coordinates = [Vector((v.co.x*1000, v.co.y*1000)) for v in verts]
    segments = [tuple(by_vert[v] for v in e.verts) for e in edges]
    _, _, triangles, origin, _, _ = delaunay_2d_cdt(coordinates, segments, [], 0, 1e-9, True)
    require(len(origin) == len(verts) and all(len(ids) == 1 for ids in origin),
            "The cut outline intersects itself or contains duplicate points.")
    # The outer loop is the rounded rectangle. Mark holes by flooding from one point
    # per bore. Tiny polygon chords must not be classified by a circular radius test.
    blocked = {tuple(sorted(seg)) for seg in segments}
    faces = [tuple(origin[i][0] for i in triangle) for triangle in triangles]
    neighbors = {}
    for i, face in enumerate(faces):
        for j in range(3):
            key = tuple(sorted((face[j], face[(j+1)%3])))
            neighbors.setdefault(key, []).append(i)
    seeds = set()
    for edge, connected in neighbors.items():
        if len(connected) == 1 and edge not in blocked:
            seeds.update(connected)
    for x, y in centers:
        p = Vector((x*1000, y*1000))
        for i, face in enumerate(faces):
            a, b, c = (coordinates[k] for k in face)
            if min((b-a).cross(p-a), (c-b).cross(p-b), (a-c).cross(p-c)) >= -1e-7:
                seeds.add(i)
                break
        else:
            raise ValueError("A hole center lies outside the base.")
    omitted = set(seeds)
    while seeds:
        i = seeds.pop()
        face = faces[i]
        for j in range(3):
            edge = tuple(sorted((face[j], face[(j+1)%3])))
            if edge not in blocked:
                for adjacent in neighbors[edge]:
                    if adjacent not in omitted:
                        omitted.add(adjacent)
                        seeds.add(adjacent)
    for i, face in enumerate(faces):
        if i not in omitted:
            new = bm.faces.new([verts[k] for k in reversed(face)])
            new.material_index = material_index
    for v in verts:
        v.co.z = 0


def finish(config, destination):
    name = config["name"]
    require(name and name not in (".", "..") and Path(name).name == name, "Invalid model name.")
    require(not destination.exists() or (destination.is_dir() and not any(destination.iterdir())),
            "Choose a new or empty output directory.")
    obj, = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    require(not obj.modifiers and not obj.data.shape_keys, "Bake the blank’s modifiers and shape keys before shaping it.")
    matrix = obj.matrix_world.copy()
    require(matrix.to_3x3().determinant() > 0, "Use a blank with a positive transform determinant.")
    obj.data = obj.data.copy()
    obj.data.transform(matrix)
    obj.parent = None
    obj.matrix_world = Matrix.Identity(4)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    min_z = min(v.co.z for v in obj.data.vertices)
    high = max(v.co.z for v in obj.data.vertices)
    require(abs(min_z) < 1e-7 and high > .001, "Place the base at Z = 0, with one Blender unit equal to one meter.")
    bounds = [x*.001 for x in config["base_bounds_mm"]]
    radius = .001*config["corner_radius_mm"]
    slopes = config["inset_per_height"]
    shrink = config.get("radius_loss_per_height", .21)
    holes = config.get("screws", {"centers_mm": []})
    centers = [(x*.001, y*.001) for x,y in holes["centers_mm"]]
    shaft = .0005*holes.get("shaft_diameter_mm", 5.5)
    head = .0005*holes.get("head_diameter_mm", 10.5)
    recess = .001*holes.get("recess_mm", 4.2)
    angle = math.radians(holes.get("included_angle_deg", 90))
    margin = .001*holes.get("rim_clearance_mm", 2)
    min_neck = .001*holes.get("min_shaft_length_mm", 9)
    require(0 < shaft < head and 0 < angle < math.pi and recess >= 0 and
            min_neck > 0 and margin > 0, "Invalid hole dimensions or clearances.")
    require(min(slopes) >= 0 and shrink >= 0, "The side taper and corner radius reduction must be nonnegative.")
    for i, p in enumerate(centers):
        require(all(math.dist(p,q) > 2*(head+margin) for q in centers[:i]), "The screw holes are too close together.")
    cone = (head-shaft)/math.tan(angle/2)
    mat = bpy.data.materials.new("Cut faces")
    mat.diffuse_color = (.43, .43, .43, 1)
    envelope = [rounded_section(bounds, slopes, radius, shrink, z) for z in (-.001, high+.001)]
    make_tool(obj, mat, *ring_solid(envelope), "INTERSECT")
    require(len(obj.data.polygons) > 0, "The perimeter cut removed the entire model.")
    floor_verts = [v.co for v in obj.data.vertices if abs(v.co.z) < 1e-7]
    require(floor_verts, "The perimeter cut removed the base.")
    measured = [aggregate(p[axis] for p in floor_verts)
                for axis in (0, 1) for aggregate in (min, max)]
    require(max(abs(actual-target) for actual, target in zip(measured, bounds)) < 2e-6,
            "The blank does not cover the requested footprint.")
    before = ray_tree(obj.data)
    seats = []
    for x,y in centers:
        heights = []
        for r in (0, shaft, (shaft+head)/2, head, head+margin):
            for px,py in xy_ring(x, y, r, 72 if r else 1):
                hits = crossings(before, px, py, high)
                require(len(hits) == 2 and abs(hits[-1]) < 1e-6,
                        "This hole crosses an undercut, multiple shells, or the outer edge. Move its center.")
                heights.append(hits[0])
        seat = min(heights)-recess
        neck = seat-cone
        require(neck >= min_neck, "Too little material remains beneath the countersink. Move its center.")
        seats.append(seat)
        rings = []
        for r,z in ((shaft,-.002), (shaft,neck), (head,seat), (head,high+.002)):
            rings.append([(x+r*math.cos(math.tau*i/96), y+r*math.sin(math.tau*i/96), z)
                          for i in range(96)])
        make_tool(obj, mat, *ring_solid(rings), "DIFFERENCE")

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    # Exact booleans can leave collinear vertices at the foot of a large side
    # n-gon. Triangulate sides first so their flat ears are included in the
    # floor replacement and cannot fold across the newly rebuilt cap.
    sides = [f for f in bm.faces if len(f.verts)>3 and any(abs(v.co.z)>=1e-7 for v in f.verts)]
    bmesh.ops.triangulate(bm, faces=sides, ngon_method="EAR_CLIP")
    triangulate_base(bm, centers)
    bm.normal_update()
    require(all(e.is_manifold and e.is_contiguous for e in bm.edges), "The mesh is open or has inconsistent winding.")
    require(all(f.calc_area() > 1e-18 for f in bm.faces), "Degenerate faces found. Retriangulate the cut surfaces.")
    reached = {next(iter(bm.verts))}
    frontier = list(reached)
    while frontier:
        v = frontier.pop()
        for e in v.link_edges:
            other = e.other_vert(v)
            if other not in reached:
                reached.add(other)
                frontier.append(other)
    require(len(reached)==len(bm.verts) and len(bm.verts)-len(bm.edges)+len(bm.faces)==2-2*len(centers)
            and bm.calc_volume(signed=True)>0, "Check the connected components, through-hole count, and signed volume.")
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    after = ray_tree(obj.data)
    triangle_verts = [set(tri.vertices) for tri in obj.data.loop_triangles]
    require(not any(a < b and triangle_verts[a].isdisjoint(triangle_verts[b])
                    for a, b in after.overlap(after)),
            "Two triangles with no shared vertices intersect.")
    for (x,y),seat in zip(centers,seats):
        for px,py in xy_ring(x,y,shaft*.99):
            require(not crossings(after,px,py,high), "A through-hole is blocked.")
        r = (head+shaft)/2
        for px,py in xy_ring(x,y,r):
            hit = crossings(after,px,py,high)
            require(hit and abs(hit[0]-(seat-(head-r)/math.tan(angle/2))) < .00004,
                    "The countersink cone does not match the specified screw seat.")
        for px,py in xy_ring(x,y,head+.00004):
            hit = crossings(after,px,py,high)
            require(hit and hit[0]-seat >= recess-.00015, "The screw head has insufficient clearance below the rim.")
    obj.name = name
    obj.data.name = name
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.
    scene.unit_settings.length_unit = "MILLIMETERS"
    bpy.context.view_layer.update()
    center = sum((Vector(v) for v in obj.bound_box), Vector())/8
    side_view = Matrix(((0,-1,0),(0,0,1),(-1,0,0))).transposed().to_quaternion()
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.region_3d.view_rotation = side_view
                space.region_3d.view_location = center
                space.region_3d.view_distance = 1.65*max(obj.dimensions)
                space.region_3d.view_perspective = "ORTHO"
                space.clip_start = .00005
                space.shading.type = "SOLID"
                space.shading.color_type = "TEXTURE"
                space.overlay.show_overlays = False
    bpy.ops.file.pack_all()
    missing = list(bpy.utils.blend_paths(packed=False, absolute=True))
    require(not missing, f"Pack the external resources before saving: {missing}")
    destination.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(destination/(name+".blend")), compress=True)
    bpy.ops.wm.stl_export(filepath=str(destination/(name+".stl")), export_selected_objects=True,
                          global_scale=1000., use_scene_unit=False, forward_axis="Y", up_axis="Z")
    print("Model", name, "Dimensions (mm)", [round(d*1000,3) for d in obj.dimensions],
          "Screw seat elevations above the base (mm)", [round(d*1000,3) for d in seats])


if __name__ == "__main__":
    config_path, output_path = sys.argv[sys.argv.index("--")+1:]
    finish(json.loads(Path(config_path).read_text()), Path(output_path).resolve())
