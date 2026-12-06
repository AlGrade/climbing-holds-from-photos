# Check the Blender file and STL

Save the Blender file with the rock texture packed into it. Reopen it and inspect the texture, scale and lip from an oblique angle. In a side view with solid shading, check that the geometry still shows the undercut.

Export a binary STL in millimeters. If the Blender model uses meters, apply the factor of 1,000 once during export. Read the STL back independently and compare its three outer dimensions with the Blender model. Its flat back should sit at Z = 0. Measure the remaining thickness between the back and the deepest point of the preserved rock surface. Exclude the modeled sidewalls and screw seats from that measurement.

Run the commands below from the project working directory. Replace `PATH_TO_SKILL` with the unpacked skill directory and `hold.stl` with your STL file.

```sh
python3 "PATH_TO_SKILL/scripts/check_stl.py" "hold.stl"
```

The checker verifies that the triangles form one closed, consistently oriented solid with positive volume and a contact area on the bed. It also checks for degenerate triangles. To compare dimensions, pass `--dimensions-mm X Y Z` with the expected measurements in millimeters. For a topology check, pass `--through-holes N`. Count both drilled holes and natural tunnels in the rock. Use zero for a solid with no through-holes. Check the triangulated mesh separately for self-intersections. For countersunk holes, inspect a cross-section through each screw axis to verify the conical seat, the clearance above the screw head and the open shaft.

Place the checked `.blend` and `.stl` in the requested output directory. Keep intermediate files and inspection views in the working directory. Include the model dimensions in millimeters when handing the STL to a printing service. The geometry checks can be completed before a printer is chosen.

## Prepare a project for a specific printer

When a slicer project is requested, import the checked STL at 100% in millimeters. Select the profile for the actual printer, nozzle, build plate and filament. Ask for any missing detail that would change the profile. Test-slicing works offline.

1. Compare the dimensions in the slicer with the Blender measurements. Place the flat back on the bed and check that the part fits within the usable build volume, including the required margins. If it is too large, check its orientation and agree on any change in scale with the user.
2. Save the project in the slicer's native format. Reopen and slice the saved project. Investigate repair messages and warnings. In the layer preview, inspect the first layer, the perimeter walls around any screw holes and the first unsupported paths beneath the lip. For long bridges or paths starting in midair, compare a supported version and check whether its supports can be removed from the undercut.
3. Deliver the verified slicer project and report the printer, material, support settings, estimated time and material usage from that slice. If the appropriate slicer is unavailable, deliver the Blender file and checked STL and state that a printer-specific test slice is pending. These checks cover fabrication of the model. Load-bearing use as a mounted climbing hold requires separate mechanical validation.

### Optional Bambu Lab A1 helper for macOS

The [A1 project helper](../scripts/a1_project.py) automates one FDM setup in Bambu Studio on macOS. It targets the A1 with a 0.4 mm nozzle and textured PEI plate. Its process uses a 0.12 mm layer height, four wall loops, five top and five bottom shell layers, and 10% grid infill. For other printers, nozzles, plates or process settings, use the workflow above with the appropriate slicer.

This example uses PETG Matte. Replace the value of `--filament` with the exact installed Bambu profile name for the spool. The second positional argument is the path to a new working directory.

```sh
python3 "PATH_TO_SKILL/scripts/a1_project.py" "hold.stl" "a1-test-slice" --filament "Bambu PETG Matte @BBL A1"
```

The helper creates an editable 3MF, verifies its saved settings and slices that file locally. It checks placement, repair messages and G-code output, then reports estimated print time, filament weight and slicer warnings. The example uses no supports by default. To compare automatic tree supports, run the command again with `--support` and a fresh output directory. After checking the layer preview, copy the selected 3MF to the delivery directory.
