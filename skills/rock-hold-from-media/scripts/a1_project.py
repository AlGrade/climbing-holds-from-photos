#!/usr/bin/env python3
"""Create a Bambu Lab A1 project from a millimeter STL and test-slice the saved project locally."""
import argparse
import json
import math
from pathlib import Path
import subprocess
from xml.etree import ElementTree
from zipfile import ZipFile


def load_profile(profiles, group, name):
    files = {path.stem: path for path in (profiles / "BBL" / group).rglob("*.json")}

    def resolve(current):
        if current not in files:
            raise ValueError(f"Missing {group} profile: {current}")
        raw = json.loads(files[current].read_text())
        result = resolve(raw["inherits"]) if raw.get("inherits") else {}
        for include in raw.get("include", []):
            result.update(resolve(include))
        result.update({k: v for k, v in raw.items() if k not in ("inherits", "include")})
        return result

    profile = resolve(name)
    profile["version"] = json.loads((profiles / "BBL.json").read_text())["version"]
    return profile


def slice_hold(args):
    source = args.stl.resolve(strict=True)
    if source.suffix.lower() != ".stl":
        raise ValueError("Provide an STL in millimeters with its flat back facing down.")
    app = args.app.resolve(strict=True) / "Contents"
    binary = app / "MacOS/BambuStudio"
    profiles = app / "Resources/profiles"
    selected = {
        "machine": "Bambu Lab A1 0.4 nozzle",
        "process": "0.12mm Fine @BBL A1",
        "filament": args.filament,
    }
    directory = args.work.resolve()
    directory.mkdir(parents=True, exist_ok=False)
    for group, name in selected.items():
        profile = load_profile(profiles, group, name)
        if group == "machine" and not all(profile.get(k) for k in ("machine_start_gcode", "machine_end_gcode")):
            raise ValueError("The machine profile is missing the start or end G-code.")
        if group == "process":
            settings = {
                "wall_loops": "4", "top_shell_layers": "5", "bottom_shell_layers": "5",
                "sparse_infill_density": "10%", "sparse_infill_pattern": "grid",
                "enable_support": "1" if args.support else "0",
            }
            if args.support:
                settings.update(support_type="tree(auto)", support_threshold_angle="30")
            changed = sorted(k for k, v in settings.items() if profile.get(k) != v)
            profile.update(settings)
            profile["different_settings_to_system"] = [";".join(changed)]
        (directory / (group + ".json")).write_text(json.dumps(profile))

    def run(folder, arguments):
        with (folder / "bambu.log").open("w") as log:
            subprocess.run([binary, "--debug", "2", "--datadir", directory / "prefs",
                            "--outputdir", folder, *arguments],
                           cwd=folder, stdout=log, stderr=subprocess.STDOUT, check=True)

    project = directory / (source.stem + ".3mf")
    run(directory, ["--load-settings", f"{directory}/machine.json;{directory}/process.json",
                    "--load-filaments", directory / "filament.json", "--curr-bed-type", "Textured PEI Plate",
                    "--arrange", "1", "--orient", "0", "--export-3mf", project.name, source])
    check = {
        **settings, "printer_model": "Bambu Lab A1", "nozzle_diameter": ["0.4"], "layer_height": "0.12",
        "filament_settings_id": [args.filament], "curr_bed_type": "Textured PEI Plate",
    }
    with ZipFile(project) as archive:
        actual = json.loads(archive.read("Metadata/project_settings.config"))
        for key, expected in check.items():
            if actual.get(key) != expected:
                raise ValueError(f"Unexpected 3MF setting for {key}: found {actual.get(key)!r}, expected {expected!r}")
        mesh_stat = ElementTree.fromstring(archive.read("Metadata/model_settings.config")).find(".//mesh_stat")
        if mesh_stat is None or any(int(v) for k, v in mesh_stat.attrib.items() if k != "face_count"):
            raise ValueError(f"Review the slicer mesh repair report: {mesh_stat.attrib if mesh_stat is not None else 'no data'}")

    sliced = directory / "slice"
    sliced.mkdir()
    run(sliced, ["--arrange", "0", "--orient", "0", "--slice", "1", project])
    result = json.loads((sliced / "result.json").read_text())
    if result["return_code"] or not math.isclose(result["layer_height"], 0.12, abs_tol=0.0001):
        raise ValueError(f"The test slice failed. Inspect the logs in {sliced}.")
    plate, = result["sliced_plates"]
    obj, = plate["objects"]
    b = obj["bbox"]
    sizes = [b[k] for k in ("width", "depth", "height")]
    if (abs(b["z"]) > 0.01 or min(sizes) <= 0 or min(b["x"], b["y"]) < -0.01 or
            any(b[k] + size > 256.01 for k, size in zip("xyz", sizes))):
        raise ValueError(f"Check the placement in the A1 build volume: {b}")
    if not (sliced / "plate_1.gcode").stat().st_size:
        raise ValueError("The sliced G-code file is empty.")
    report = {"project": str(project), "dimensions_mm": sizes,
              "minutes": round(plate["total_predication"] / 60, 1),
              "filament_g": round(sum(f["total_used_g"] for f in plate["filaments"]), 2),
              "supports_enabled": bool(args.support), "warning": plate["warning_message"]}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if report["warning"]:
        raise ValueError("Review the slicer warning before handing off the project.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stl", type=Path)
    parser.add_argument("work", type=Path, help="New working directory for the 3MF, G-code and validation logs.")
    parser.add_argument("--filament", default="Bambu PETG Matte @BBL A1", help="Exact name of the installed Bambu filament profile.")
    parser.add_argument("--support", action="store_true", help="Create a comparison slice with automatic tree supports.")
    parser.add_argument("--app", type=Path, default=Path("/Applications/BambuStudio.app"))
    slice_hold(parser.parse_args())
