"""Pull vanilla parts into the open Blender scene (run inside Blender, or in a --python script).

    import sys; sys.path.append(r"<kitbash>/tools"); import grab
    grab.LIB = r"<kitbash>/library"
    door = grab.part("futo", "door_dside_f")             # one object, appended with its materials and textures
    car  = grab.car("futo", classes={"door", "bumper"})   # several parts of one car, as a list
    grab.find(cls="wheel", wheelbase=2.4)                 # [(car, bone, tris, size)] from index.json

Parts keep the position they had in their own car (metres, +Y forward, origin at the car's centre), so a part from
another car lands where it sat there: move it onto your own body's matching spot. Object names are <car>__<bone>.
Needs the library built locally (see README): the .blend files are not in the repo.
"""
import bpy, json, os

LIB = os.environ.get("KITBASH_LIB", "")

def _blend(car):
    f = os.path.join(LIB, "blend", car + ".blend")
    if not os.path.exists(f):
        raise FileNotFoundError(f"{f}: build the library first (README)")
    return f

def part(car, bone, collection=None):
    name = f"{car}__{bone}"
    before = set(bpy.data.objects)
    bpy.ops.wm.append(directory=os.path.join(_blend(car), "Object") + os.sep, filename=name)
    new = [o for o in bpy.data.objects if o not in before]
    if not new:
        raise KeyError(f"{name} not in {car}.blend")
    obj = new[0]
    if collection is not None:   # append links to the active collection; move it if asked
        for c in list(obj.users_collection):
            c.objects.unlink(obj)
        collection.objects.link(obj)
    return obj

def car(car_name, classes=None, collection=None):
    idx = json.load(open(os.path.join(LIB, "catalog", car_name + ".json")))
    return [part(car_name, p["bone"], collection) for p in idx["parts"] if not classes or p["class"] in classes]

def find(cls=None, bone=None, make=None, wheelbase=None, wb_tol=0.1, max_tris=None):
    out = []
    for c in json.load(open(os.path.join(LIB, "index.json"))):
        if make and make.lower() not in (c["make"] or "").lower():
            continue
        if wheelbase and (c["wheelbase"] is None or abs(c["wheelbase"] - wheelbase) > wb_tol):
            continue
        for p in c["parts"]:
            if (cls and p["class"] != cls) or (bone and bone not in p["bone"]) or (max_tris and p["tris"] > max_tris):
                continue
            out.append((c["car"], p["bone"], p["tris"], p["size"]))
    return out
