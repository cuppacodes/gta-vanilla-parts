"""Search the parts library.

    python find_part.py <library dir> [--class door] [--bone door_dside_f] [--car futo] [--make Karin]
                        [--vclass SPORTS] [--max-tris N] [--min-tris N] [--size x y z --tol 0.15] [--shader paint]
                        [--wheelbase 2.4 --wb-tol 0.1] [--limit 40]

Prints: car, bone, class, tris, size (x y z metres) and the .blend that holds it. Append a part from Blender with
    bpy.ops.wm.append(directory="<blend>/Object/", filename="<object name>")
"""
import argparse, json, os

ap = argparse.ArgumentParser()
ap.add_argument("lib"); ap.add_argument("--class", dest="cls"); ap.add_argument("--bone"); ap.add_argument("--car")
ap.add_argument("--make"); ap.add_argument("--vclass"); ap.add_argument("--max-tris", type=int); ap.add_argument("--min-tris", type=int)
ap.add_argument("--size", type=float, nargs=3); ap.add_argument("--tol", type=float, default=0.15)
ap.add_argument("--shader"); ap.add_argument("--wheelbase", type=float); ap.add_argument("--wb-tol", type=float, default=0.1)
ap.add_argument("--limit", type=int, default=40)
a = ap.parse_args()
cars = json.load(open(os.path.join(a.lib, "index.json")))
rows = []
for c in cars:
    if a.car and a.car.lower() not in c["car"]:
        continue
    if a.make and a.make.lower() not in (c["make"] or "").lower():
        continue
    if a.vclass and a.vclass.upper() not in (c["class"] or "").upper():
        continue
    if a.wheelbase and (c["wheelbase"] is None or abs(c["wheelbase"] - a.wheelbase) > a.wb_tol):
        continue
    for p in c["parts"]:
        if a.cls and p["class"] != a.cls:
            continue
        if a.bone and a.bone not in p["bone"]:
            continue
        if a.max_tris and p["tris"] > a.max_tris:
            continue
        if a.min_tris and p["tris"] < a.min_tris:
            continue
        if a.shader and not any(a.shader in m["shader"] for m in p["materials"]):
            continue
        if a.size:
            # sizes are in the car's frame: compare as a sorted triple so a part rotated on its bone still matches
            if any(abs(x - y) > a.tol for x, y in zip(sorted(p["size"]), sorted(a.size))):
                continue
        rows.append((c, p))
print(f"{len(rows)} parts")
for c, p in rows[:a.limit]:
    print(f"{c['car']:<16} {p['bone']:<18} {p['class']:<10} {p['tris']:>6} tris  {p['size'][0]:.2f} x {p['size'][1]:.2f} x {p['size'][2]:.2f}  "
          f"{os.path.join(a.lib, 'blend', c['car'] + '.blend')}  [{p['object']}]")
