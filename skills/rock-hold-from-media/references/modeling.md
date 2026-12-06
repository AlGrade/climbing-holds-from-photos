# Shape the hold from a scaled scan

## Identify the rock surface

Work on a copy of the scaled, textured scan. Find the requested outcrop from several angles using its lip, cracks, and neighboring features. If the crop is ambiguous, show an annotated view with the proposed outline. Interpret dimensions such as “remove 3 cm from the left” in the agreed view.

Set up an orthographic working view. Place the mounting plane in XY with the rock face pointing toward +Z and the back toward −Z. Identify the top and left of the reference view. To transfer a screenshot crop to the scan, use its camera or viewport transform. If that transform is unavailable, render several textured views from known cameras and match landmarks between the screenshot and the renders. For a large set of features, SIFT with outlier rejection is one option. Raycast from the known cameras to get world coordinates, then fit the screenshot projection to these 2D–3D correspondences. Check the fit against additional landmarks spread across the image and inspect the side profile.

Keep one connected patch of the scanned surface, including the underside of the lip and enough surrounding rock for the crop. Remove the scale reference, background, and disconnected fragments from the working copy. Inspect several cross-sections through the lip. A ray parallel to Z can hit a true undercut more than once. A height map would discard the lower intersections. Retain the original geometry and use the photographs for color and texture.

## Build the blank and its flat back

Lay out the finished footprint at the foot of the tapered sides. Allow more room on the taller side if needed. Set the stock bounds a few millimeters outside the finished footprint where scan coverage is complete. Express both sets of bounds in the same local coordinate frame.

Set the base elevation to `lowest retained surface Z − desired backing thickness`, including the underside of the lip when finding the lowest point. A non-load-bearing mold master might use 1.5 mm of backing. Choose the thickness for the material, process, and intended use. The final crop can remove the point that set the original minimum. Measure the thickness again inside the **finished footprint**.

For rectangular stock, [build_blank.py](../scripts/build_blank.py) clips the scan along four planes and closes the sides and base. It takes an open, scaled scan with one Blender unit per meter. Run the examples from the project working directory. Substitute the installed skill directory for `PATH_TO_SKILL`, and use bounds measured on the current scan.

```sh
blender -b aligned.blend --python-exit-code 1 --python "PATH_TO_SKILL/scripts/build_blank.py" -- blank.blend --stock-mm -74 74 -54 54 --backing-mm 1.5
```

The next step needs a single closed blank with its flat base at Z = 0. If a cutting plane crosses several separate outlines, inspect the segmentation and crop position. Trace the boundary in **mesh connectivity order** around an overhang. Sorting boundary points by X or Y can swap points that lie above one another. Keep the original surface UVs and materials, and give newly cut faces a neutral material.

## Round the corners, taper the sides, and add holes

Choose corner radii and side angles to suit the hold's size and the projection of the lip. For example, a 144 × 104 mm footprint can have four 20 mm corner radii. A side at **56.2° to the mounting plane** moves inward by 0.67 mm for each millimeter of height. To match the angles of two sides, use the same inset per unit height, `k = 1 / tan(angle to mounting plane)`. Extend the foot of the taller side when the taper would otherwise cut into the gripping edge or a screw seat. The other sides can use their own angles.

For mounting holes, use the number and layout required by the intended fasteners. Find solid material across the full depth of each hole, clear of the hand contact area and the undercut. Verify each location in side view. Size the shaft clearance, head diameter, included countersink angle, and depth for the intended screw. Measure the recess around the entire head. An adequate recess at the center can still leave the head exposed at the lowest point of an uneven rim.

[form_hold.py](../scripts/form_hold.py) uses Blender's exact Boolean solver to cut the perimeter taper and rounded outline, then adds any specified countersinks. The example uses three holes for one screw type. Set the bounds, radii, and hole positions from each new scan. Fields ending in `_mm` take millimeters. The countersink angle is the full included angle in degrees. For a mold master without holes, omit `screws` or set its `centers_mm` to an empty list. Save the configuration in the working directory.

```json
{
  "name": "sample-hold",
  "base_bounds_mm": [-72, 72, -52, 52],
  "corner_radius_mm": 20,
  "inset_per_height": [0.35, 0.40, 0.67, 0.67],
  "radius_loss_per_height": 0.21,
  "screws": {
    "centers_mm": [[-40, -20], [0, -22], [40, -20]],
    "shaft_diameter_mm": 5.5,
    "head_diameter_mm": 10.5,
    "included_angle_deg": 90,
    "recess_mm": 4.2,
    "min_shaft_length_mm": 9,
    "rim_clearance_mm": 2
  }
}
```

Both `base_bounds_mm` and `inset_per_height` use the order **X−, X+, Y−, Y+**. The parameter `radius_loss_per_height` sets how much the corner radius decreases per millimeter of height. Give one XY center per hole. The parameter `min_shaft_length_mm` sets the minimum straight length from the back to the start of the cone. The parameter `rim_clearance_mm` extends the surface check beyond the edge of the head. If a hole intersects an undercut or lacks sufficient material, inspect the top and side views, relocate its center, and run the tool again.

```sh
blender -b blank.blend --python-exit-code 1 --python "PATH_TO_SKILL/scripts/form_hold.py" -- hold.json output
```

Use the path to the installed Blender executable if `blender` is unavailable on the command line. Supply a new or empty output directory. The tool triangulates the flat back around the holes and verifies the countersinks, through-holes, mesh connectivity, orientation, and volume. It writes an editable Blender file with packed textures and a binary STL in millimeters.

## Verify the finished model

- Overlay front and side views of the result on matching scan views. Measure the distance between the back and the deepest retained rock, excluding the constructed base, tapered sides, and hole surfaces. If cropping left more backing than intended, adjust the blank's base elevation and rebuild. Across the preserved grip area, compare sections or use a grid of rays and compare **all intersections** on the scan and model, especially under the lip. Measure the side angles on straight profile segments and verify the footprint.
- Load the exported STL independently. Check its dimensions in millimeters and verify one consistently oriented, closed body without self-intersections or overlapping base faces. If the rock contains no natural tunnels, its Euler characteristic should be `2 − 2 × number of through-holes`. A section just above the base should have one outer contour and one inner contour per hole. A section through a countersink should reproduce its cone and the required head recess below the lowest point of the surrounding rim.
- When a slicer project is requested, slice the final model. Inspect the first layer, the toolpaths beneath the lip, and any screw seats for long bridges or paths starting in midair. Include warnings, print time, and material consumption from this slice. These checks cover fabrication of the model. Load capacity requires separate mechanical testing.
