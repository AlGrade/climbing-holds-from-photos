"""Fit one physical scale to both long and both short 3D card edges in each view."""
import argparse
import json
import math
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("measurement", type=Path, nargs="+", help="JSON with four ordered 3D corners per file")
    parser.add_argument("--long-mm", type=float, default=85.60)
    parser.add_argument("--short-mm", type=float, default=53.98)
    args = parser.parse_args()
    if not all(map(math.isfinite, (args.long_mm, args.short_mm))) or not 0 < args.short_mm < args.long_mm:
        parser.error("The reference must have positive dimensions, with the long side greater than the short side.")
    targets = [args.long_mm, args.short_mm] * 2
    views = []
    for path in args.measurement:
        try:
            corners = json.loads(path.read_text())["corners"]
            if len(corners) != 4 or any(len(p) != 3 or not all(map(math.isfinite, p)) for p in corners):
                raise ValueError("Four finite XYZ points are required.")
            edges = [math.dist(corners[i], corners[(i + 1) % 4]) for i in range(4)]
            diagonals = [math.dist(corners[i], corners[i + 2]) for i in range(2)]
            if min(edges + diagonals) <= 0 or edges[0] + edges[2] <= edges[1] + edges[3]:
                raise ValueError("List corners in perimeter order, starting with a long edge.")
        except (OSError, KeyError, TypeError, ValueError) as exc:
            parser.error(f"{path}: {exc}")
        views.append((path.name, edges, diagonals))

    def fit(groups):
        return (sum(e * t for edges in groups for e, t in zip(edges, targets)) /
                sum(e * e for edges in groups for e in edges))

    scale = fit([edges for _, edges, _ in views])
    output = {"mm_per_input_unit": scale, "m_per_input_unit": scale / 1000,
              "target_edges_mm": targets, "target_diagonal_mm": math.hypot(*targets[:2]), "measurements": []}
    for name, edges, diagonals in views:
        scaled_edges = [scale * e for e in edges]
        errors = [value - target for value, target in zip(scaled_edges, targets)]
        output["measurements"].append({"file": name, "view_mm_per_input_unit": fit([edges]),
                                    "edges_mm": scaled_edges, "edge_errors_mm": errors,
                                    "diagonals_mm": [scale * d for d in diagonals]})
    print(json.dumps(output, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
