#!/usr/bin/env python3
"""Validate an exported binary STL in the millimeter units used by the slicer."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import struct


def inspect(path, bores, expected):
    counts, winding = Counter(), Counter()
    groups = {}
    points = {}
    volume = 0.0
    area_floor = 0.0

    def group(vertex):
        while groups[vertex] != vertex:
            groups[vertex] = groups[groups[vertex]]
            vertex = groups[vertex]
        return vertex

    with path.open("rb") as stream:
        stream.seek(80)
        total, = struct.unpack("<I", stream.read(4))
        if total == 0 or path.stat().st_size != 84 + total * 50:
            raise ValueError("The file is not a complete binary STL.")
        for _ in range(total):
            values = struct.unpack("<12fH", stream.read(50))
            a, b, c = values[3:6], values[6:9], values[9:12]
            if not all(math.isfinite(x) for v in (a, b, c) for x in v):
                raise ValueError("A vertex has a non-finite coordinate.")
            ab = [y-x for x,y in zip(a,b)]
            ac = [y-x for x,y in zip(a,c)]
            normal = [ab[(i+1)%3]*ac[(i+2)%3] - ab[(i+2)%3]*ac[(i+1)%3] for i in range(3)]
            if math.hypot(*normal) == 0:
                raise ValueError("The mesh contains a degenerate triangle.")
            volume += sum(x*y for x,y in zip(a,normal)) / 6
            if max(abs(p[2]) for p in (a,b,c)) < 0.001:
                area_floor += abs(normal[2])/2
            ids = [points.setdefault(v,len(points)) for v in (a,b,c)]
            for start,end in zip(ids,ids[1:]+ids[:1]):
                edge = min(start,end), max(start,end)
                counts[edge] += 1
                winding[edge] += 1 if start < end else -1
                groups.setdefault(start,start)
                groups.setdefault(end,end)
                groups[group(start)] = group(end)

    mins = [min(v[i] for v in points) for i in range(3)]
    dimensions = [max(v[i] for v in points)-mins[i] for i in range(3)]
    euler = len(points) - len(counts) + total
    if any(n != 2 for n in counts.values()) or any(winding.values()):
        raise ValueError("An edge is open, shared by more than two faces or inconsistently oriented.")
    if len({group(v) for v in groups}) != 1 or volume <= 0:
        raise ValueError("The mesh must have one connected component and positive volume.")
    if abs(mins[2]) > 0.001 or area_floor <= 0:
        raise ValueError("The model needs a flat base at Z = 0.")
    if bores is not None and euler != 2 - 2*bores:
        raise ValueError(f"Unexpected topology: Euler characteristic {euler}.")
    if expected and any(abs(a-b)>0.02 for a,b in zip(dimensions,expected)):
        raise ValueError(f"Dimension mismatch in millimeters. Expected {expected}, measured {dimensions}.")
    return {"dimensions_mm": dimensions, "base_area_mm2": area_floor, "triangles": total,
            "euler": euler, "volume_cm3": volume/1000}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stl", type=Path)
    parser.add_argument("--through-holes", type=int, help="Expected total number of through-holes, including natural tunnels.")
    parser.add_argument("--dimensions-mm", nargs=3, type=float, metavar=("X", "Y", "Z"))
    args = parser.parse_args()
    print(json.dumps(inspect(args.stl, args.through_holes, args.dimensions_mm), indent=2))
