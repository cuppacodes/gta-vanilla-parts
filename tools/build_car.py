"""Blender (headless): turn one partsdump export into a parts .blend and a catalog json.

    blender --background --python build_car.py -- <library dir> <car>

Reads  <lib>/raw/<car>/<car>.yft.xml (+ _hi, textures) and <lib>/raw/_shared (vehshare textures).
Writes <lib>/blend/<car>.blend   one object per bone part, highest LOD only, named <car>__<bone>, Sollumz materials kept,
                                 images linked relative to the .blend
       <lib>/catalog/<car>.json  per part: class, tris, size, origin, shaders, textures, LOD tri counts
Parts keep their place in the car's own frame (metres, +Y forward), so putting a part back where it came from is
"do nothing". Collision, the armature and lower LODs are dropped.
"""
import bpy, sys, os, re, json
from mathutils import Vector

lib, car = sys.argv[sys.argv.index("--") + 1:][:2]
raw = os.path.join(lib, "raw")
src = os.path.join(raw, car)
os.makedirs(os.path.join(lib, "blend"), exist_ok=True)
os.makedirs(os.path.join(lib, "catalog"), exist_ok=True)

# bone name -> part class (first match wins); the bone names are Rockstar's, shared by every vehicle
CLASSES = [
    ("body", r"^(chassis|bodyshell|chassis_dummy)$"),
    ("door", r"^door_"), ("bonnet", r"^bonnet"), ("boot", r"^boot"), ("bumper", r"^bumper_"),
    ("wing", r"^wing_"), ("window", r"^window|^windscreen"),
    ("light", r"light|indicator|siren|^extralight"), ("wheel", r"^(wheel|hub)_"), ("suspension", r"^suspension"),
    ("steering", r"^steeringwheel"), ("exhaust", r"^exhaust"), ("seat", r"^seat_|^interiorlight"),
    ("mirror", r"mirror"), ("gauge", r"^dials$"), ("extra", r"^extra_"), ("misc", r"^misc_"),
    ("plate", r"^platelight|^numberplate|plate"), ("engine", r"engine|^bobble|^gear|^turret|^weapon"),
    ("fuel", r"petrol|fuel"), ("handle", r"handle|^spoiler"),
]
def classify(bone):
    for c, rx in CLASSES:
        if re.search(rx, bone):
            return c
    return "other"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.preferences.addon_enable(module="bl_ext.user_default.sollumz")
r = bpy.ops.sollumz.import_assets(directory=src + os.sep, files=[{"name": car + ".yft.xml"}])
if "FINISHED" not in r:
    raise SystemExit("import failed: " + car)

def tris(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)

LEVELS = ["very_high", "high", "medium", "low", "very_low"]
parts, info = [], []
for o in list(bpy.data.objects):
    if o.type != "MESH" or getattr(o, "sollum_type", "") != "sollumz_drawable_model":
        continue
    lods = o.sz_lods
    lt = {}
    for lv in LEVELS:
        m = getattr(lods, lv).mesh
        if m is not None:
            lt[lv] = tris(m)
    lods.set_highest_lod_active()
    parts.append(o)

# wheel_lf.child is the one shared wheel drawable
car_bones = {}
for a in bpy.data.objects:
    if a.type == "ARMATURE":
        for b in a.data.bones:
            car_bones[b.name] = (a.matrix_world @ b.head_local)

lod_counts = {}
for o in parts:
    lod_counts[o.name] ={lv: tris(getattr(o.sz_lods, lv).mesh) for lv in LEVELS if getattr(o.sz_lods, lv).mesh is not None}

# keep only parts; world transform stays
keep = set(parts)
for o in list(bpy.data.objects):
    if o in keep:
        continue
    bpy.data.objects.remove(o, do_unlink=True)

coll = bpy.data.collections.new(car)
bpy.context.scene.collection.children.link(coll)
shared = os.path.join(raw, "_shared")
catalog = {"car": car, "parts": []}
mins = Vector((1e9,) * 3); maxs = Vector((-1e9,) * 3)
for o in parts:
    mw = o.matrix_world.copy()
    o.parent = None
    o.matrix_world = mw
    orig = o.name
    bone = orig[:-6] if orig.endswith(".child") else orig
    o.name = f"{car}__{bone}"
    for c in list(o.users_collection):
        c.objects.unlink(o)
    coll.objects.link(o)
    # drop the lower LOD meshes so the part is one plain mesh
    lods = o.sz_lods
    for lv in LEVELS:
        l = getattr(lods, lv)
        if l.mesh_ref is not None:
            l.mesh_ref = None
    me = o.data
    me.name = o.name
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = Vector((min(v[i] for v in bb) for i in range(3))); hi = Vector((max(v[i] for v in bb) for i in range(3)))
    for i in range(3):
        mins[i] = min(mins[i], lo[i]); maxs[i] = max(maxs[i], hi[i])
    mats = []
    for s in o.material_slots:
        mt = s.material
        if mt is None:
            continue
        texs = []
        for n in mt.node_tree.nodes:
            if n.bl_idname == "ShaderNodeTexImage" and n.image:
                texs.append(os.path.splitext(os.path.basename(n.image.filepath or n.image.name))[0].lower())
        mats.append({"material": mt.name, "shader": mt.shader_properties.filename, "textures": sorted(set(texs))})
    bone_pos = car_bones.get(bone)
    o["part_car"] = car; o["part_bone"] = bone; o["part_class"] = classify(bone)
    catalog["parts"].append({
        "object": o.name, "bone": bone, "class": classify(bone), "tris": tris(me), "verts": len(me.vertices),
        "size": [round(hi[i] - lo[i], 3) for i in range(3)],
        "center": [round((hi[i] + lo[i]) / 2, 3) for i in range(3)],
        "bone_pos": [round(c, 3) for c in bone_pos] if bone_pos is not None else None,
        "lod_tris": lod_counts.get(orig),
        "materials": mats,
    })

# resolve textures: next to the xml first, then the shared vehshare dumps; then make every path relative to the .blend
def find_tex(name):
    base = os.path.splitext(os.path.basename(bpy.path.abspath(name)))[0].lower()
    for d in (src, shared):
        f = os.path.join(d, base + ".dds")
        if os.path.exists(f):
            return f
    return None
unresolved = []
for img in bpy.data.images:
    if img.users == 0 and img.name in ("Render Result",):
        continue
    f = find_tex(img.filepath or img.name)
    if f:
        # written by hand: relative to <lib>/blend, where the .blend is saved ("//../raw/<car>/x.dds")
        img.filepath = "//" + os.path.relpath(f, os.path.join(lib, "blend")).replace(os.sep, "/")
        img.source = "FILE"
    else:
        unresolved.append(img.name)

catalog["bbox_min"] = [round(v, 3) for v in mins]; catalog["bbox_max"] = [round(v, 3) for v in maxs]
catalog["bones"] = {k: [round(c, 3) for c in v] for k, v in car_bones.items()}
catalog["unresolved_textures"] = sorted(set(unresolved))
catalog["total_tris"] = sum(p["tris"] for p in catalog["parts"])
sf = os.path.join(src, "_source.txt")
catalog["source"] = open(sf).read().splitlines() if os.path.exists(sf) else []

out = os.path.join(lib, "blend", car + ".blend")
bpy.ops.wm.save_as_mainfile(filepath=out, relative_remap=False, compress=True)
with open(os.path.join(lib, "catalog", car + ".json"), "w") as fh:
    json.dump(catalog, fh, indent=1)
print(f"BUILT {car}: {len(catalog['parts'])} parts, {catalog['total_tris']} tris, unresolved textures: {len(unresolved)}")
