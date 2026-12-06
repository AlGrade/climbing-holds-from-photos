"""Lift virtual card corners from an orthographic render to scan world coordinates."""
import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector


def measure(scene, spec):
    camera = scene.camera
    if not camera or camera.data.type != "ORTHO" or scene.render.use_border:
        raise ValueError("Set an active orthographic camera and render the full frame.")
    width, height = spec["image_size"]
    if min(width, height) <= 0:
        raise ValueError("Image dimensions must be positive.")
    render = scene.render
    expected = (render.resolution_x * render.resolution_percentage // 100,
                render.resolution_y * render.resolution_percentage // 100)
    if (width, height) != expected:
        raise ValueError(f"Expected full-frame dimensions of {expected} pixels.")
    corners = np.asarray(spec["corners_px"], dtype=float)
    if corners.shape != (4, 2) or not np.isfinite(corners).all():
        raise ValueError("Provide four virtual card corners in image pixels.")
    if np.any(corners < 0) or np.any(corners >= [width, height]):
        raise ValueError("All four card corners must lie within the render.")
    edges = np.roll(corners, -1, axis=0) - corners
    turns = edges[:, 0] * np.roll(edges[:, 1], -1) - edges[:, 1] * np.roll(edges[:, 0], -1)
    if not (np.all(turns > 0) or np.all(turns < 0)):
        raise ValueError("List the four card corners in perimeter order.")
    deps = bpy.context.evaluated_depsgraph_get()
    scan = scene.objects[spec["scan_object"]]
    if scan.type != "MESH":
        raise ValueError("scan_object must name the visible scan mesh.")
    camera = camera.evaluated_get(deps)
    frame = np.array([tuple(p) for p in camera.data.view_frame(scene=scene)])
    left, bottom = frame[:, :2].min(axis=0)
    right, top = frame[:, :2].max(axis=0)
    rotation = camera.matrix_world.to_quaternion()
    forward = rotation @ Vector((0, 0, -1))
    position = camera.matrix_world.translation

    def origin(pixel):
        u, v = (pixel + .5) / [width, height]
        return position + rotation @ Vector((left + u * (right - left), top - v * (top - bottom), 0))

    samples = []
    depths = []
    for v in np.linspace(.035, .965, 27):
        for u in np.linspace(.035, .965, 41):
            point = (1-v) * ((1-u)*corners[0] + u*corners[1]) + v * ((1-u)*corners[3] + u*corners[2])
            start = origin(point)
            hit, location, _, _, obj, _ = scene.ray_cast(deps, start, forward, distance=camera.data.clip_end)
            if hit and obj.original == scan.original:
                depths.append((location - start).dot(forward))
                samples.append((u, v))
    samples = np.asarray(samples)
    depths = np.asarray(depths)
    if len(samples) < 0.6 * 27 * 41:
        raise ValueError("Too few rays hit the card interior. Check the view and the selected scan mesh.")
    estimates = []
    residuals = []
    for corner, uv in zip(corners, [[0, 0], [1, 0], [1, 1], [0, 1]]):
        local = np.linalg.norm(samples - uv, axis=1) < .20
        offsets = samples[local] - uv
        values = depths[local]
        matrix = np.column_stack((np.ones(len(values)), offsets))
        keep = np.ones(len(values), dtype=bool)
        for iteration in range(4):
            if keep.sum() < 12:
                raise ValueError("A card corner is obscured or outside the reconstructed surface.")
            params, _, rank, _ = np.linalg.lstsq(matrix[keep], values[keep], rcond=None)
            if rank != 3:
                raise ValueError("Insufficient surface coverage at a card corner.")
            errors = np.abs(matrix @ params - values)
            if iteration < 3:
                tolerance = max(3.8 * np.median(errors[keep]), abs(right-left) * .0001)
                keep = errors <= tolerance
        depth = float(params[0])
        estimates.append(list(origin(corner) + depth * forward))
        residuals.append(float(np.sqrt(np.mean(errors[keep] ** 2))))
    return {"corners": estimates, "card_interior_hits": len(samples),
            "corner_fit_rms_world_units": residuals}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("marks", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    result = measure(bpy.context.scene, json.loads(args.marks.read_text()))
    with args.output.open("x") as f:
        json.dump(result, f, indent=2, allow_nan=False)


if __name__ == "__main__":
    main()
