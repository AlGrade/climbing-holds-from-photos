# 3D Modeling and Printing Climbing Holds from Photos

**Rock Hold from Media** is a Codex skill for turning photos of a hold at the crag into a textured Blender model and a full-size STL for 3D printing. Take overlapping photos from different angles. If the hold is incut, get a photo or a short video from below. Include a ruler for scale, or measure the distance between two points you can pick out on the rock.

## From rock face to printable hold

| Rock face | Textured 3D scan |
| --- | --- |
| ![The edge on the original rock face](docs/images/rock-face.jpg) | ![The scanned edge with its photo texture and triangle mesh](docs/images/photogrammetry-scan.jpg) |

| First Blender model | Rounded outline |
| --- | --- |
| ![First model with square corners](docs/images/first-blender-model.jpg) | ![Smaller cut with rounded corners](docs/images/rounded-hold.jpg) |

| Final model | Side profile |
| --- | --- |
| ![Finished hold with three countersunk screw holes](docs/images/final-climbing-hold.jpg) | ![Side view of the incut and flat back](docs/images/final-hold-profile.jpg) |

| On the printer |
| --- |
| <img src="docs/images/printing-the-hold.jpg" alt="The A1 printing the base of the hold with three screw holes visible" width="480"> |

| Infill | Printed hold |
| --- | --- |
| ![Open grid inside the hold as the A1 prints](docs/images/hold-infill.jpg) | ![Finished hold on the build plate with its rock texture and three screw holes](docs/images/printed-hold.jpg) |

## Use the skill

Copy [the rock-hold-from-media folder](skills/rock-hold-from-media) into your Codex skills directory. A typical per-user location is `~/.agents/skills/`. Keep the scripts and references together with `SKILL.md`.

In a new Codex chat, attach the photos or provide their folder and describe the hold you want to reproduce. For example:

> Use $rock-hold-from-media to make a replica of the hold I circled in the photo. The two tape marks are 100 mm apart. Give it a flat back, leave it undrilled and save the Blender file and STL in the Samples folder.

Blender is required for modeling. For photogrammetry, use Apple Object Capture or COLMAP with OpenMVS. You can also start from an existing textured scan. If you request a slicer project, specify the printer, nozzle and material. A test slice checks how the part will print. Load-bearing performance requires separate testing.

See the [skill instructions](skills/rock-hold-from-media/SKILL.md) for the complete workflow.
