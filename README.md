# 3D Modeling and Printing Climbing Holds from Photos

**Rock Hold from Media** is a Codex skill for recreating a real climbing hold in Blender. It uses photogrammetry to reconstruct the rock from overlapping photos. A walkthrough video can add views beneath the lip. A ruler in the photos or a known distance on the rock sets the scale for the textured Blender model and the full-size STL for 3D printing.

## From rock face to printable hold

Follow the same ledge through the scan and two design iterations. The overhanging lip is the feature to watch as the surrounding rock is trimmed away.

| Rock face | Textured 3D scan |
| --- | --- |
| ![Natural rock ledge with an undercut beneath the lip](docs/images/rock-face.jpg) | ![Photogrammetry scan of the ledge, with photo texture on the left and the triangle mesh on the right](docs/images/photogrammetry-scan.jpg) |
| The source photo shows the rock surface the fingers touch. | The split view shows the photo texture on the left and the reconstructed mesh on the right. |

| First Blender model | Rounded outline |
| --- | --- |
| ![First Blender model with straight sides and a flat mounting face](docs/images/first-blender-model.jpg) | ![Cropped climbing hold with rounded corners around the rock surface](docs/images/rounded-hold.jpg) |
| The first crop gives the ledge a flat back and leaves square corners. | A tighter crop and rounded corners reduce the material around the gripping surface. |

| Final model | Side profile |
| --- | --- |
| ![Final 3D-printable climbing hold with tapered sides and three recessed screw holes](docs/images/final-climbing-hold.jpg) | ![Side view showing the overhanging lip, the recess beneath it and the flat back](docs/images/final-hold-profile.jpg) |
| The finished hold measures 138.4 × 97.5 × 33.2 mm. The three screw seats are recessed below the rock surface. | The taller side has a longer base so both ends meet the flat back at the same angle. The recess beneath the lip stays open. |

## Use the skill

Copy [the rock-hold-from-media folder](skills/rock-hold-from-media) into your Codex skills directory. A typical per-user location is `~/.agents/skills/`. Keep the scripts and references together with `SKILL.md`.

In a new Codex chat, attach the photos or provide their folder and describe the hold you want to reproduce. For example:

> Use $rock-hold-from-media to model the ledge marked in my photo. The two tape marks are 100 mm apart. Give it a flat back, leave it undrilled and save the Blender file and STL in the Samples folder.

Blender is required for modeling. To build a new scan, the skill describes Apple Object Capture and a COLMAP/OpenMVS workflow. You can also start from an existing textured scan. If you request a slicer project, specify the printer, nozzle and material. A test slice checks how the part will print. Load-bearing performance requires separate testing.

See the [skill instructions](skills/rock-hold-from-media/SKILL.md) for the complete workflow.
