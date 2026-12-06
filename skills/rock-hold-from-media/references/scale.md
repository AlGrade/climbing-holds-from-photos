# Set the scale from a measured reference

Measure a known distance on the textured scan before cropping. Use visible scale marks, two rock features with a measured straight-line separation, or a rectangular card of known size. The endpoints must have stayed fixed relative to the rock and be identifiable in 3D. A pixel distance in an oblique photograph also depends on perspective and depth.

## Scale bar or known distance

1. Locate two marks, for example the 20 mm and 120 mm marks on a ruler. Pick both in the plane of the ruler in the scan. For a distance measured on the rock, pick the same physical endpoints. Check their positions from a second view.
2. Measure their straight-line separation in world coordinates. For a model stored in meters, use `scale factor = known length in meters / measured distance in Blender units`. If a 100 mm span measures 0.125 Blender units, apply a uniform factor of `0.100 / 0.125 = 0.8`. Verify that the result measures 0.100 m.
3. Check another independently measured span when available. Without a physical reference, save the unscaled scan and ask for a measurement or a target size before export. Identify a user-selected target size as such.

## Rectangular reference card

A confirmed ID-1 card measures 85.60 × 53.98 mm. Use the actual dimensions for other reference rectangles. Measure both long edges and both short edges in the target scan's 3D coordinate system.

### Locate corners on rounded cards

1. Find the card in the original photos and the textured scan. Verify that it stayed fixed relative to the rock. Choose sharp, nearly frontal views and inspect the card for reflections or obstructions.
2. Fit a straight line to each edge between the rounded corners. Intersect adjacent lines to obtain four **virtual corners** at the full outside dimensions. List the corners in perimeter order, starting with a long edge.
3. Recover each virtual corner in the local card plane. A ray through the exact virtual corner can miss the rounded card and land on the rock behind it. The Blender helper samples the interior near each corner, fits the local plane, and extrapolates it to the edge intersection.

### Measure from an orthographic Blender render

In a working copy of the scene, aim an orthographic camera at the card and render a sharp, full-frame image with the scan texture visible. Save the camera pose and render resolution in the working file. Mark the four virtual corners on the unmodified render at its original resolution. The center of the upper-left pixel is (0, 0). The following example illustrates `view-a.json`. Substitute the correct image size, Blender mesh object name, and measured pixel coordinates.

```json
{"image_size":[1600,1000],"scan_object":"Rock scan","corners_px":[[300,200],[1290,230],[1270,810],[285,785]]}
```

Run the examples in the project working directory. Replace `blender` with the installed Blender executable and `PATH_TO_SKILL` with the directory containing `SKILL.md`.

```sh
blender -b view-a.blend --python-exit-code 1 --python "PATH_TO_SKILL/scripts/card_corners.py" -- view-a.json corners-a.json
```

The output contains the four world coordinates, the number of interior ray hits, and the local RMS fit residual at each corner in world units. Where possible, mark the edges afresh in a second view and repeat with a second file, such as `corners-b.json`. This checks the markings. Two renders of the same mesh still share any error in its reconstructed geometry.

### Recover corners from registered photos

If the card surface is incomplete in the mesh, mark the four virtual corners in at least two registered photos taken from different positions. Use the camera intrinsics and poses to construct world-space rays and triangulate each corner. Apply the corresponding lens-distortion model and check EXIF orientation, image size, and pixel conventions against the registered images. Reproject the four points into another photo as a check. When a separate reconstruction supplied the camera model, solve a similarity transform from common features to the target scan. Verify that transform on additional features before transferring the corner positions.

The scale calculator also accepts manually measured or triangulated world points. Provide one JSON file per measurement, with four XYZ triples in the same perimeter order under the `corners` key.

### Fit the scale and verify the dimensions

```sh
python3 "PATH_TO_SKILL/scripts/card_scale.py" corners-a.json corners-b.json
```

Use the available Python 3 launcher, such as `py -3` on Windows. One measurement file supplies two long and two short edges. Additional files contribute repeated measurements. Pass `--long-mm` and `--short-mm` for a different reference size.

The helper fits one least-squares scale factor to all four edges in every measurement. It reports the scaled edges, their deviations from the target lengths, both diagonals, and each view's independent scale. Both diagonals of a flat ID-1 card should measure about 101.20 mm. If the two axes suggest scales several percent apart, the diagonals differ substantially, or the views disagree, recheck the corner marks, ray hits, and reference. Look for a bent card or distorted mesh before accepting the scale.

For a model stored in meters, multiply the scan's world coordinates by `m_per_input_unit` exactly once. For a millimeter workflow use `mm_per_input_unit` instead. Keep object translations and rotations consistent across the scan. Recheck the edges on the transformed model and record the scale factor, the reference used, and the observed deviations before cropping the card away.
