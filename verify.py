"""Check the print manifest and binary STL edge incidence without CAD dependencies."""
from collections import Counter
from pathlib import Path
from struct import Struct, unpack_from
import math
import re

root = Path(__file__).resolve().parent
manifest = (root / "Baski_adetleri.txt").read_text(encoding="utf-8-sig")
parts = re.findall(r"(\d+)\s+x\s+(\S+\.stl)", manifest)
assert len(parts) == 22 and sum(int(n) for n, _ in parts) == 33
assert {name for _, name in parts} == {f.name for f in (root / "STL").glob("*.stl")}
triangle = Struct("<12x9f2x")


def check(path):
    data = path.read_bytes()
    count, = unpack_from("<I", data, 80)
    assert count and len(data) == 84 + count * triangle.size, path
    edges = Counter()
    for coords in triangle.iter_unpack(data[84:]):
        assert all(map(math.isfinite, coords)), path
        a, b, c = coords[:3], coords[3:6], coords[6:]
        assert len({a, b, c}) == 3, path
        for edge in ((a, b), (b, c), (c, a)):
            edges[tuple(sorted(edge))] += 1
    assert set(edges.values()) == {2}, path
    print(path.name, count, "triangles")


for _, name in parts:
    assert (root / "STEP" / Path(name).with_suffix(".step")).is_file(), name
    check(root / "STL" / name)
check(root / "ON_TEST" / "00_MG996R_disk_mastar.stl")
