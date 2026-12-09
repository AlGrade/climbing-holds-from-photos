---
name: rock-hold-from-media
description: Reconstruct a textured rock surface from overlapping photos and optional video, then turn the selected climbing hold into a full-scale, printable Blender model. Also works from an existing scan.
---

# Rock hold from photos and video

For a complete modeling request, deliver an editable Blender file with the rock texture packed into it and a watertight STL in millimeters. For a scan-only request, deliver the textured surface mesh. When the user asks for a printer project, also save and test-slice the project for their printer and slicer.

## Choose the method

At the start of each job, briefly assess how well the documented workflow fits the supplied material and requested output. Follow it by default. If another available method offers a concrete advantage for this hold, use it and verify the result against the source material and the same quality checks.

If a verified improvement is likely to help with future holds, explain what improved and propose the specific change to the skill. Ask for the user's explicit approval before editing the skill or its supporting files.

## Set up the project

- Use the supplied media or scan. Use the requested model name and destination. If neither is specified, choose a descriptive name and a fresh output folder in the working directory. Keep source media and intermediate files separate from the deliverables.
- Establish scale from a known physical distance, such as two marks on a ruler or the outer dimensions of a reference card. Reconstruction can begin before the measurement is available. Obtain the missing dimension before calling an export full-scale.
- Identify the intended hold from a lip, crack, or mark in a reference view. If two features are plausible, show both outlines on one image. Use the requested backing thickness, edge shape and mounting details. Ask a focused question if a missing choice would materially change the gripping surface.
- Resolve helper and reference paths relative to this skill folder. Keep working and output paths in the user's project. An existing scan can enter the workflow at measurement or modeling.

## Build and verify the hold

1. **Reconstruct the surface.** For the default photogrammetry workflow, follow the [scan guide](references/scan.md) and supplement the photos with sharp, overlapping video frames when they add viewpoints. With any method, compare the underside of the lip with the source images and inspect it in solid shading. Identify any part that lacks coverage.
2. **Set the physical scale.** Measure the reference in 3D before cropping. Scale all axes by the same factor. For a rectangular card, measure both long and both short edges. Cross-check against a second known distance when available. Follow the [scale guide](references/scale.md).
3. **Shape the hold.** Align a copy of the scan, crop the surrounding rock and close the model with a flat back behind the deepest retained rock surface. Preserve the undercut and texture. Lay out rounded corners, tapered sides and any requested countersinks on the actual model. If two sides should have the same angle, the taller side needs a longer horizontal run. The [modeling guide](references/modeling.md) includes the tools and an example configuration.
4. **Verify the deliverables.** Reopen the Blender file and check its packed textures. Independently inspect the exported STL for dimensions, watertight geometry, a flat base and the intended number of through-holes. For a printer project, slice the saved file with the chosen profile. Report the measured dimensions, link the finished files and give the slicer's time and material estimates when available. Follow the [printing guide](references/printing.md).
