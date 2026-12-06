# Reconstruct a textured rock surface

## Select photos and video frames

Run the examples from a project working directory. Replace `PATH_TO_SKILL` with the directory containing `SKILL.md` and `PATH_TO_VIDEO` with the video file. Relative output paths start in the working directory.

Use original photos for fine rock texture. A video can add views that the photos missed, especially beneath the lip. Compare rock features and the outline of the hold across a few photos and video frames to confirm that they show the same stationary surface. Use only the relevant sequence when a clip changes scenes. If the video arrives later, keep the photo-only reconstruction as an intermediate result and rerun the final reconstruction with the combined images.

For photos alone, go straight to preparing the input folder. For video, the frame selector uses FFmpeg, FFprobe, Python, OpenCV, and NumPy. It groups frames by image motion and extracts the sharpest frame from each group at source resolution. FFmpeg applies the recorded display rotation. HDR footage requires an FFmpeg build with the `zscale` and `tonemap` filters. Provide a new output directory for each clip.

```sh
uv run --python 3.12 "PATH_TO_SKILL/scripts/video_frames.py" "PATH_TO_VIDEO" clip01
```

The helper writes JPEGs to `clip01/frames/` and records approximate timestamps in `clip01/selection.json`. It can also run in a Python environment with OpenCV and NumPy installed. Set `--max-views` to limit the number of frames. Adjust `--motion` to change how much the image must move before a new group starts. For a fast pan or a brief view into an undercut, inspect that part of the clip and add any sharp frames the selection missed. Reconstruction needs both overlapping features and a change of viewpoint.

Copy the selected frames and the original photos into a fresh, flat `input` folder. Preserve photo resolution and metadata. Prefix frame names with a clip identifier such as `clip01_view_00012.jpg` so they remain unique and can be matched to camera poses. Check a contact sheet for sharpness, overlap, coverage beneath the lip, and visibility of the scale reference when one is present. Remove blurred or corrupted frames from the working set.

## Apple Object Capture on macOS

On a supported Mac, compile the helper with the Xcode Command Line Tools. The command creates a new `capture` output folder.

```sh
xcrun swiftc -parse-as-library "PATH_TO_SKILL/scripts/object_capture.swift" -o ./object_capture
./object_capture --check
./object_capture input capture > capture.log 2>&1
```

The helper uses raw detail, high feature sensitivity, and unordered input. It disables object masking so the surrounding rock and any reference marker remain in the scan. The result is `capture/scan.usdz`. The accompanying `poses.json` records each registered image name, its camera translation, and its rotation quaternion in x/y/z/w order. If poses are unavailable, measure the scale reference on the visible mesh or reconstruct its points from separately registered images. Before transferring points between reconstructions, align their coordinate systems using common features or camera poses and check the alignment on additional landmarks.

## COLMAP and OpenMVS on Windows, Linux, or macOS

When COLMAP and OpenMVS are available, use the same `input` images and create empty `sparse` and `dense` folders alongside `input`. On Windows, substitute the installed COLMAP launcher (often `COLMAP.bat`) for `colmap`. In PowerShell, invoke a quoted executable path with the `&` call operator.

1. Extract and match features, then recover the camera poses. Exhaustive matching is suitable for a modest image set. If mapping yields several models, choose the one that covers the hold and the underside of its lip. The example uses `sparse/0`. Undistort the images with that model. [COLMAP command reference](https://colmap.github.io/cli.html)

```text
colmap feature_extractor --database_path scan.db --image_path input
colmap exhaustive_matcher --database_path scan.db
colmap mapper --database_path scan.db --image_path input --output_path sparse
colmap image_undistorter --image_path input --input_path sparse/0 --output_path dense --output_type COLMAP
```

2. Import the undistorted images and cameras into OpenMVS, densify the point cloud, reconstruct the surface, and project the image texture onto the mesh. Builds with OBJ export write geometry, materials and texture images. Keep those files together. Use `TextureMesh -h` to check the available export formats. [OpenMVS workflow](https://github.com/cdcseacave/openMVS/wiki/Usage)

```text
InterfaceCOLMAP -i dense -o scene.mvs --image-folder dense/images
DensifyPointCloud scene.mvs -o scene_dense.mvs
ReconstructMesh scene_dense.mvs -p scene_dense.ply -o scene_mesh.mvs
TextureMesh scene_dense.mvs -m scene_mesh.ply --export-type obj -o scan_textured.mvs
```

## Inspect the scan in Blender

- Compare the registered image names and count with the input set. Check the views beneath the lip and those that show the scale reference.
- Import the reconstructed mesh. For USDZ, use Blender's USD importer and pack the textures. When importing OBJ, keep the MTL file and texture images with the OBJ. Check UVs and image textures and use **File → External Data → Pack Resources** to embed external assets.
- Match the original camera views. Switch to solid shading and inspect the lip, cracks, and undercut from below and in cross section. Preserve the observed shape when smoothing or remeshing. Where the source views leave a contact surface uncertain, identify the missing area and request an oblique close-up if needed.
- Establish scale and mounting orientation from identifiable features. Save the textured raw scan as a Blender file in the project working directory and reopen it to check the packed textures. Continue modeling on a copy.
