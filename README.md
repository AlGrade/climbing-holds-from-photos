# Rock Hold from Media

A Codex skill for turning photos of a rock climbing hold into a textured Blender model and a full-scale STL for 3D printing. A walkthrough video can supply extra views of the underside. A ruler, a reference card or a known distance on the rock provides the scale.

## Use the skill

Copy [the rock-hold-from-media folder](skills/rock-hold-from-media) into your Codex skills directory. A typical per-user location is `~/.agents/skills/`. Keep the scripts and references together with `SKILL.md`.

In a new Codex chat, attach the photos or provide their folder and describe the hold you want to reproduce. For example:

> Use $rock-hold-from-media to model the ledge marked in my photo. The two tape marks are 100 mm apart. Give it a flat back, leave it undrilled and save the Blender file and STL in the Samples folder.

Blender is required for modeling. To build a new scan, the skill describes Apple Object Capture and a COLMAP/OpenMVS workflow. You can also start from an existing textured scan. If you request a slicer project, specify the printer, nozzle and material. A test slice checks how the part will print. Load-bearing performance requires separate testing.

See the [skill instructions](skills/rock-hold-from-media/SKILL.md) for the complete workflow.
