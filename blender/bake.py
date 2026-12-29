"""Cuit l'eclairage Cycles dans 4 atlas, exporte assets/3d/chambre.glb + lumiere_*.webp.
Usage : blender -b chambre.blend --python bake.py -- <taille> <echantillons> <dossier de sortie>"""
import bpy, sys, os, time
SIZE, SPP, OUT = int(sys.argv[-3]), int(sys.argv[-2]), sys.argv[-1]
C = bpy.context; S = C.scene; os.makedirs(OUT, exist_ok=True)
p = C.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices()
for d in p.devices: d.use = d.type != "CPU"
S.cycles.device = "GPU"; S.cycles.samples = SPP
def select(objs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    C.view_layer.objects.active = objs[0]
done = []
for atlas in ("room", "desk", "props", "fine"):
    objs = [o for o in S.objects if o.type == "MESH" and o.get("atlas") == atlas]
    select(objs)
    for o in objs:
        if o.data.users > 1: o.data = o.data.copy()
    bpy.ops.object.convert(target="MESH")
    for o in objs:
        while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
        o.data.uv_layers.new(name="UVMap")
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode="OBJECT")
    for o in objs:
        k = o.get("td", 1)
        if k != 1:
            for l in o.data.uv_layers[0].data: l.uv = l.uv*k
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="FRACTION", margin=6.0/SIZE, shape_method="AABB")
    bpy.ops.object.mode_set(mode="OBJECT")
    still = [o for o in objs if not o.name.startswith(("anim_", "proj_"))]; mov = [o for o in objs if o not in still]
    # rejoint le decor fixe ; matrices appliquees, coords "Object" figees apres coup : on garde l'aspect monde
    if still:
        select(still); bpy.ops.object.join(); st = C.view_layer.objects.active; st.name = "static_"+atlas
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); mov.append(st)
    done.append((atlas, mov))
imgs = {}
S.render.bake.use_pass_direct = S.render.bake.use_pass_indirect = S.render.bake.use_pass_diffuse = S.render.bake.use_pass_emit = True
S.render.bake.use_pass_glossy = False; S.render.bake.use_pass_transmission = False; S.render.bake.margin = 3
for atlas, objs in done:
    t = time.time(); im = bpy.data.images.new("bake_"+atlas, SIZE, SIZE, float_buffer=True, alpha=False); imgs[atlas] = im
    for m in {s.material for o in objs for s in o.material_slots}:
        n = m.node_tree.nodes.get("BAKE") or m.node_tree.nodes.new("ShaderNodeTexImage"); n.name = "BAKE"; n.image = im
        for x in m.node_tree.nodes: x.select = False
        n.select = True; m.node_tree.nodes.active = n
    for i, o in enumerate(objs):
        select([o]); bpy.ops.object.bake(type="COMBINED", use_clear=(i == 0), margin=3)
    print("CUISSON", atlas, round(time.time()-t, 1), "s", flush=True)
# debruitage OIDN + rendu de couleur AgX, via le compositeur
ng = bpy.data.node_groups.new("denoise", "CompositorNodeTree"); ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
ni, nd, no = ng.nodes.new("CompositorNodeImage"), ng.nodes.new("CompositorNodeDenoise"), ng.nodes.new("NodeGroupOutput")
ng.links.new(ni.outputs[0], nd.inputs[0]); ng.links.new(nd.outputs[0], no.inputs[0]); S.compositing_node_group = ng; S.render.use_compositing = True
S.render.resolution_x = S.render.resolution_y = SIZE; S.render.resolution_percentage = 100
S.render.image_settings.file_format = "WEBP"; S.render.image_settings.quality = 88; S.render.image_settings.color_mode = "RGB"
for a, im in imgs.items():
    ni.image = im; S.render.filepath = os.path.join(OUT, "lumiere_%s.webp" % a); bpy.ops.render.render(write_still=True)
for o in list(S.objects):
    if o.type in ("LIGHT", "CAMERA"): bpy.data.objects.remove(o)
plain = bpy.data.materials.new("plain")
for o in S.objects:
    if o.type == "MESH":
        o.data.materials.clear(); o.data.materials.append(plain)
        for q in o.data.polygons: q.material_index = 0
        for a in [a.name for a in o.data.attributes if a.name in ("sharp_face", "sharp_edge", "custom_normal")]: o.data.attributes.remove(o.data.attributes[a])
        for q in o.data.polygons: q.use_smooth = True
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "chambre.glb"), export_format="GLB", export_normals=False, export_extras=True, export_yup=True, export_animations=False)
print("EXPORT OK", len(S.objects))
