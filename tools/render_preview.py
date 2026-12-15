"""Blender (headless): preview render of a parts .blend (all its parts, in the car's own frame).

    blender --background --python render_preview.py -- <car.blend> <out.png> [front|side|top]

Sollumz shader materials do not render in Blender, so the picture swaps in plain Principled materials
(diffuse texture where there is one, else grey). The .blend on disk is not changed.
"""
import bpy, sys, math
from mathutils import Vector

blend, out = sys.argv[sys.argv.index("--") + 1:][:2]
view = (sys.argv[sys.argv.index("--") + 1:] + ["front"])[2]
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene

def simple(mat):
    tex = None
    for n in mat.node_tree.nodes:
        if n.bl_idname == "ShaderNodeTexImage" and n.image and ("diffuse" in n.name.lower() or "diffuse" in (n.label or "").lower()):
            tex = n.image
            break
    m = bpy.data.materials.new(mat.name + "_prev")
    bs = m.node_tree.nodes["Principled BSDF"]
    if tex:
        t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = tex
        m.node_tree.links.new(t.outputs["Color"], bs.inputs["Base Color"])
    else:
        bs.inputs["Base Color"].default_value = (0.6, 0.6, 0.65, 1)
    return m

lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
for o in bpy.data.objects:
    if o.type != "MESH":
        continue
    for i, s in enumerate(o.material_slots):
        if s.material:
            s.material = simple(s.material)
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
ctr = (lo + hi) / 2; size = (hi - lo).length

w = bpy.data.worlds.new("w"); w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.8, 0.82, 0.85, 1); sc.world = w
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sun.data.energy = 3
sun.rotation_euler = (math.radians(50), 0, math.radians(35)); sc.collection.objects.link(sun)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
dirs = {"front": Vector((-0.8, 1.0, 0.45)), "side": Vector((-1.0, 0.0, 0.15)), "top": Vector((0, -0.01, 1.0))}
d = dirs.get(view, dirs["front"]).normalized()
cam.location = ctr + d * size * 1.8
cam.rotation_euler = (ctr - cam.location).to_track_quat("-Z", "Y").to_euler()
sc.render.engine = [e.identifier for e in sc.render.bl_rna.properties["engine"].enum_items if e.identifier.startswith("BLENDER_EEVEE")][0]
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("RENDERED", out)
