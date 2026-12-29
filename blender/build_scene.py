"""Construit la chambre-bureau du portfolio. Lancer dans Blender 5.x (Z vers le haut, metres).
Chaque objet porte obj["atlas"] = room | desk | props | none, utilise ensuite par bake.py."""
import bpy, bmesh, math, os
from mathutils import Vector, Matrix, noise
HERE = globals().get("HERE") or os.path.dirname(os.path.abspath(__file__))
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras, bpy.data.curves):
    for d in list(coll): coll.remove(d)
C = bpy.context; S = C.scene

# ------------------------------------------------------------------ materiaux
def srgb(h):
    h = h.lstrip("#"); v = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return [c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4 for c in v] + [1]
MATS = {}
def mat(hexa, rough=.75, emit=0, wood=False, planks=False, fabric=False):
    key = (hexa, rough, emit, wood, planks, fabric)
    if key in MATS: return MATS[key]
    m = bpy.data.materials.new("M_%s_%d" % (hexa.strip("#"), len(MATS))); m.use_nodes = True
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = srgb(hexa); b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = srgb(hexa); b.inputs["Emission Strength"].default_value = emit
    if wood or planks or fabric:
        N, L = nt.nodes.new, nt.links.new
        tc = N("ShaderNodeTexCoord"); mp = N("ShaderNodeMapping"); nz = N("ShaderNodeTexNoise")
        mp.inputs["Scale"].default_value = (3, 30, 30) if not fabric else (90, 90, 90)
        nz.inputs["Scale"].default_value = 1.6 if not fabric else 2; nz.inputs["Detail"].default_value = 6
        L(tc.outputs["Object"], mp.inputs["Vector"]); L(mp.outputs["Vector"], nz.inputs["Vector"])
        hs = N("ShaderNodeHueSaturation"); hs.inputs["Color"].default_value = srgb(hexa)
        mr = N("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = .62; mr.inputs["To Max"].default_value = 1.38
        L(nz.outputs[0], mr.inputs["Value"]); L(mr.outputs[0], hs.inputs["Value"]); out = hs.outputs[0]
        if planks:
            br = N("ShaderNodeTexBrick"); br.inputs["Scale"].default_value = 1
            br.inputs["Brick Width"].default_value = 1.3; br.inputs["Row Height"].default_value = .16
            br.inputs["Mortar Size"].default_value = .0035
            br.inputs["Color1"].default_value = (.72, .72, .72, 1); br.inputs["Color2"].default_value = (1.2, 1.2, 1.2, 1)
            br.inputs["Mortar"].default_value = (.2, .2, .2, 1)
            L(tc.outputs["Object"], br.inputs["Vector"])
            mx = N("ShaderNodeVectorMath"); mx.operation = "MULTIPLY"
            L(out, mx.inputs[0]); L(br.outputs["Color"], mx.inputs[1]); out = mx.outputs[0]
        L(out, b.inputs["Base Color"])
    MATS[key] = m; return m
WALL, FLOOR = mat("#2f4a63", .95), mat("#8a5a36", .6, planks=True)
OAK, WAL = mat("#b98550", .6, wood=True), mat("#6b4329", .6, wood=True)
BLK, DRK, GRY, WHT = mat("#15181e", .5), mat("#262c36", .6), mat("#7d8796", .5), mat("#e9e4da", .7)
SKIN, HAIR, HOOD, JEAN = mat("#c98d68", .6), mat("#3a2417", .7), mat("#2b6f86", .9, fabric=True), mat("#26344e", .9, fabric=True)
CYAN = mat("#22d3ee", .5, 5); GREEN, BRASS = mat("#2f7d4f", .7), mat("#d3a24a", .35)
DOTS = ["#22d3ee", "#38bdf8", "#2dd4bf", "#60a5fa", "#34d399", "#a78bfa"]

# ------------------------------------------------------------------ outils
def reg(o, name, m, atlas, smooth=True):
    o.name = name; o["atlas"] = atlas
    if m: o.data.materials.clear(); o.data.materials.append(m)
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    return o
def mesh(name, v, f, m, atlas, smooth=False, loc=(0, 0, 0), rot=(0, 0, 0)):
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.update()
    o = bpy.data.objects.new(name, me); C.collection.objects.link(o); o.location = loc; o.rotation_euler = rot
    return reg(o, name, m, atlas, smooth)
def bevel(o, w, seg=2):
    b = o.modifiers.new("bev", "BEVEL"); b.width = w; b.segments = seg; b.limit_method = "ANGLE"; b.harden_normals = True
    return o
def box(name, loc, size, m, atlas, bev=.008, rot=(0, 0, 0), seg=2):
    x, y, z = [s/2 for s in size]
    v = [(a*x, b*y, c*z) for c in (-1, 1) for b in (-1, 1) for a in (-1, 1)]
    f = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    o = mesh(name, v, f, m, atlas, bool(bev), loc, rot)
    return bevel(o, min(bev, min(size)*.45), seg) if bev else o
def lathe(name, prof, loc, m, atlas, n=28, scale=(1, 1, 1), rot=(0, 0, 0)):
    v, f = [], []
    for r, z in prof:
        for i in range(n):
            a = 2*math.pi*i/n; v.append((r*math.cos(a)*scale[0], r*math.sin(a)*scale[1], z*scale[2]))
    for k in range(len(prof)-1):
        for i in range(n):
            j = (i+1) % n; f.append((k*n+i, k*n+j, (k+1)*n+j, (k+1)*n+i))
    f.append(tuple(range(n))[::-1]); f.append(tuple((len(prof)-1)*n+i for i in range(n)))
    o = mesh(name, v, f, m, atlas, True, loc, rot)
    e = o.modifiers.new("es", "EDGE_SPLIT"); e.split_angle = math.radians(50); return o
def cyl(name, loc, r, h, m, atlas, rot=(0, 0, 0), n=24, r2=None):
    return lathe(name, [(r, -h/2), (r if r2 is None else r2, h/2)], loc, m, atlas, n, rot=rot)
def sph(name, loc, scale, m, atlas, seg=24, rot=(0, 0, 0)):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg//2, radius=1)
    bmesh.ops.scale(bm, vec=scale, verts=bm.verts); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); C.collection.objects.link(o); o.location = loc; o.rotation_euler = rot
    return reg(o, name, m, atlas)
def tube(name, pts, r, m, atlas, smooth=True, res=3, cyclic=False, steps=8):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 1; cu.bevel_resolution = res
    cu.resolution_u = steps; cu.use_fill_caps = True
    s = cu.splines.new("NURBS" if smooth else "POLY"); s.points.add(len(pts)-1)
    for i, p in enumerate(pts):
        s.points[i].co = (*p, 1); s.points[i].radius = r[i] if isinstance(r, (list, tuple)) else r
    s.use_cyclic_u = cyclic
    if smooth: s.order_u = 3; s.use_endpoint_u = not cyclic
    t = bpy.data.objects.new(name, cu); C.collection.objects.link(t)
    me = bpy.data.meshes.new_from_object(t.evaluated_get(C.evaluated_depsgraph_get()))
    bpy.data.objects.remove(t); o = bpy.data.objects.new(name, me); C.collection.objects.link(o)
    return reg(o, name, m, atlas)
def quad(name, center, w, h, right, up, m, atlas="none"):
    c, r, u = Vector(center), Vector(right).normalized()*w/2, Vector(up).normalized()*h/2
    o = mesh(name, [c-r-u, c+r-u, c+r+u, c-r+u], [(0, 1, 2, 3)], m, atlas)
    uv = o.data.uv_layers.new(name="UVMap")
    for i, p in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]): uv.data[i].uv = p
    return o
def text(name, body, loc, size, m, atlas, rot):
    cu = bpy.data.curves.new(name, "FONT"); cu.body = body; cu.size = size; cu.extrude = .001; cu.resolution_u = 2
    t = bpy.data.objects.new(name, cu); C.collection.objects.link(t)
    me = bpy.data.meshes.new_from_object(t.evaluated_get(C.evaluated_depsgraph_get()))
    bpy.data.objects.remove(t); o = bpy.data.objects.new(name, me); C.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot; return reg(o, name, m, atlas, False)
def empty(name, loc):
    e = bpy.data.objects.new(name, None); e.location = loc; e["atlas"] = "none"; C.collection.objects.link(e); return e
def join(objs, name, origin):
    dg = C.evaluated_depsgraph_get(); bm = bmesh.new(); mats = []
    for o in objs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world)
        idx = []
        for mm in me.materials:
            if mm not in mats: mats.append(mm)
            idx.append(mats.index(mm))
        for p in me.polygons: p.material_index = idx[p.material_index]
        bm.from_mesh(me); bpy.data.meshes.remove(me)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.transform(Matrix.Translation(-Vector(origin)))
    for mm in mats: me.materials.append(mm)
    a = objs[0]["atlas"]
    for o in objs: bpy.data.objects.remove(o, do_unlink=True)
    o = bpy.data.objects.new(name, me); o.location = origin; o["atlas"] = a; C.collection.objects.link(o); return o
R = math.radians

# ------------------------------------------------------------------ piece
box("floor", (1.2, -1.25, -.05), (8.6, 7.7, .1), FLOOR, "room", 0)
box("wall_l", (-3.05, -1.25, 1.5), (.1, 7.7, 3), WALL, "room", 0)
WX, WZ0, WZ1 = 1.0, 1.42, 2.5
box("wb1", ((-3.0-WX)/2, 2.55, 1.5), (3.0-WX, .1, 3), WALL, "room", 0)
box("wb2", ((5.5+WX)/2, 2.55, 1.5), (5.5-WX, .1, 3), WALL, "room", 0)
box("wb3", (0, 2.55, WZ0/2), (2*WX, .1, WZ0), WALL, "room", 0)
box("wb4", (0, 2.55, (3+WZ1)/2), (2*WX, .1, 3-WZ1), WALL, "room", 0)
box("base_b", (1.25, 2.485, .05), (8.5, .03, .1), WHT, "room", .006)
box("base_l", (-2.985, -1.3, .05), (.03, 7.5, .1), WHT, "room", .006)
for z in (WZ0, WZ1): box("wf", (0, 2.52, z), (2*WX+.12, .13, .06), WHT, "room")
for x in (-WX, 0, WX): box("wf", (x, 2.52, (WZ0+WZ1)/2), (.055, .11, WZ1-WZ0), WHT, "room")
box("sill", (0, 2.44, WZ0-.02), (2*WX+.2, .2, .035), WHT, "room")
quad("screen_window", (0, 2.9, 1.96), 3.4, 1.7, (1, 0, 0), (0, 0, 1), mat("#2a4a86", 1, .8))
cyl("rug_desk", (0, .75, .008), 1.15, .016, mat("#c9b79a", 1, fabric=True), "room", n=56)
cyl("rug_desk2", (0, .75, .010), .95, .016, mat("#24586b", 1, fabric=True), "room", n=56)
cyl("rug_c", (-1.95, -1.4, .008), .95, .016, mat("#a8543a", 1, fabric=True), "room", n=56)

# ------------------------------------------------------------------ bureau
D = "desk"
box("top", (0, 1.95, .74), (2.2, .85, .04), OAK, D, .012)
for x in (-1, 1):
    for y in (1.6, 2.3): box("leg", (x, y, .36), (.05, .05, .72), BLK, D)
    box("legb", (x, 1.95, .03), (.05, .75, .04), BLK, D)
box("drawers", (.72, 1.97, .43), (.42, .68, .56), WHT, D)
for i in range(3):
    box("dr", (.72, 1.622, .24+i*.185), (.39, .02, .17), WHT, D); box("drh", (.72, 1.603, .29+i*.185), (.12, .015, .012), BRASS, D, .003)
box("pad", (0, 1.76, .764), (.95, .36, .006), DRK, D, .002)
for sx, nm in ((-1, "L"), (1, "R")):
    c = Vector((sx*.355, 2.08, 1.16)); ang = -sx*R(13); rt = Vector((math.cos(ang), math.sin(ang), 0)); nrm = Vector((rt.y, -rt.x, 0))
    box("mon"+nm, c, (.68, .03, .41), BLK, D, .01, (0, 0, ang))
    quad("screen_"+nm, c+nrm*.0165, .655, .385, rt, (0, 0, 1), mat("#5fb4d8" if sx < 0 else "#4aa7c9", 1, 2.2))
    box("ms", c-nrm*.05+Vector((0, 0, -.2)), (.05, .03, .42), GRY, D, .008, (0, 0, ang)); box("mb", (c.x, 2.12, .768), (.24, .17, .012), GRY, D, .005, (0, 0, ang))
box("kb", (0, 1.72, .776), (.44, .14, .018), DRK, D, .006)
for r in range(4):
    for k in range(13):
        box("k", (-.196+k*.0327, 1.673+r*.031, .789), (.027, .025, .01), CYAN if (r, k) in ((3, 0), (0, 6)) else mat("#3a4352", .6), D, .003, seg=1)
sph("mouse", (.33, 1.7, .782), (.03, .05, .018), BLK, D, 16)
lathe("mug", [(.038, 0), (.042, .006), (.042, .095), (.036, .095), (.036, .02), (.001, .018)], (-.5, 1.72, .762), mat("#e6733a", .5), D)
tube("mugh", [(-.54, 1.72, .84), (-.58, 1.72, .845), (-.58, 1.72, .79), (-.54, 1.72, .785)], .007, mat("#e6733a", .5), D)
cyl("coffee", (-.5, 1.72, .84), .0355, .004, mat("#2b1608", .3), D); empty("steam", (-.5, 1.72, .87))
# lampe
lathe("lb", [(.085, 0), (.085, .018), (.02, .026)], (-.92, 2.08, .76), BLK, D)
tube("la", [(-.92, 2.08, .78), (-1.0, 2.12, 1.18)], .009, BLK, D, False); tube("la2", [(-1.0, 2.12, 1.18), (-.78, 1.97, 1.42)], .009, BLK, D, False)
sph("lj", (-1.0, 2.12, 1.18), (.018,)*3, BRASS, D, 12)
lathe("shade", [(.095, -.09), (.05, .02), (.03, .05), (.001, .05)], (-.76, 1.955, 1.40), mat("#e6733a", .5), D, rot=(R(12), R(14), 0))
sph("bulb", (-.755, 1.95, 1.345), (.032,)*3, mat("#ffd9a0", 1, 30), D, 14)
# plante, livres
lathe("pot", [(.05, 0), (.068, .11), (.06, .11), (.058, .095), (.001, .09)], (.93, 2.15, .76), WHT, D)
def leaves(base, n, L, w, atlas, m, seed=0):
    for i in range(n):
        a = i*2.399+seed; tilt = .25+.75*((i*.618) % 1); l = L*(.7+.3*((i*.37) % 1)); v = []; f = []
        for k in range(7):
            t = k/6; rr = l*t*math.sin(tilt)*(1+.25*t); zz = l*t*math.cos(tilt)-.25*l*t*t*tilt; ww = w*math.sin(math.pi*min(1, .06+t*.94))**.8
            for s in (-1, 0, 1): v.append((rr*math.cos(a)-s*ww*math.sin(a), rr*math.sin(a)+s*ww*math.cos(a), zz+abs(s)*ww*.35))
        for k in range(6):
            for s in (0, 1): q = k*3+s; f.append((q, q+1, q+4, q+3))
        o = mesh("leaf", v, f, m, atlas, True, base); sd = o.modifiers.new("s", "SOLIDIFY"); sd.thickness = .002
leaves((.93, 2.15, .85), 13, .27, .032, D, GREEN)
for i, (h, w) in enumerate((("#d8b04c", .2), ("#c4523c", .21), ("#e9e4da", .19))): box("bk", (-.93, 1.75, .775+i*.03), (w, .15, .027), mat(h, .8), D, .004, (0, 0, .12*i))

# ------------------------------------------------------------------ chaise et Mehdi (de dos, face a +Y)
Y = 1.08
box("seat", (0, Y, .47), (.52, .5, .09), DRK, D, .04, seg=4); box("back", (0, Y-.29, .83), (.47, .075, .5), DRK, D, .036, (R(6), 0, 0), 4)
box("backs", (0, Y-.337, .83), (.05, .02, .52), mat("#22d3ee", .6), D, .008, (R(6), 0, 0)); box("lk", (0, Y-.27, .52), (.09, .05, .22), BLK, D)
cyl("cc", (0, Y, .26), .03, .34, GRY, D)
for i in range(5):
    a = 2*math.pi*i/5+.3; e = (.3*math.cos(a), Y+.3*math.sin(a)); tube("cl", [(0, Y, .12), (*e, .07)], [.026, .016], BLK, D, False); sph("cw", (*e, .035), (.03,)*3, BLK, D, 12)
for s in (-1, 1): box("ar", (s*.3, Y+.0, .69), (.06, .27, .03), BLK, D, .012); box("arp", (s*.3, Y-.02, .58), (.03, .05, .2), BLK, D)
lathe("torso", [(.12, .5), (.175, .54), (.185, .64), (.18, .8), (.2, .95), (.205, 1.04), (.175, 1.115), (.115, 1.165), (.07, 1.19)], (0, Y-.03, 0), HOOD, D, 32, (1, .68, 1), (R(-3), 0, 0))
for s in (-1, 1):
    tube("arm", [(s*.165, Y-.01, 1.085), (s*.265, Y+.03, 1.02), (s*.33, Y+.17, .83), (s*.27, Y+.36, .80), (s*.15, 1.655, .815)], [.078, .083, .066, .058, .04], HOOD, D, res=5)
    tube("leg_", [(s*.09, Y, .57), (s*.13, Y+.3, .585), (s*.14, Y+.44, .5), (s*.14, Y+.42, .12)], [.095, .088, .075, .055], JEAN, D, res=4)
    box("shoe", (s*.14, Y+.47, .05), (.1, .26, .09), WHT, D, .035, seg=3)
    h = [sph("h", (s*.135, 1.69, .812), (.038, .045, .02), SKIN, D, 14)]
    for k in range(4): h.append(tube("f", [(s*.135+(k-1.5)*.018, 1.715, .815), (s*.135+(k-1.5)*.021, 1.75, .817), (s*.135+(k-1.5)*.021, 1.762, .797)], .0085, SKIN, D, res=2, steps=3))
    join(h, "anim_hand_"+("L" if s < 0 else "R"), (s*.14, 1.655, .81))
tube("hood", [(.125*math.cos(a), Y-.05+.105*math.sin(a), 1.165-.035*math.sin(a)) for a in [2*math.pi*i/10 for i in range(10)]], [.038+.03*max(0, -math.sin(2*math.pi*i/10)) for i in range(10)], HOOD, D, res=5, cyclic=True)
cyl("neck", (0, Y-.02, 1.215), .056, .13, SKIN, D)
HC = Vector((0, Y+.005, 1.385)); head = [sph("hd", HC, (.108, .125, .142), SKIN, D, 32)]
hair = sph("hair", HC+Vector((0, -.006, .012)), (.119, .135, .147), HAIR, D, 64)
bm = bmesh.new(); bm.from_mesh(hair.data); kill = []
for v in bm.verts:
    x, y, z = v.co
    if (y > .07 and z < .07) or z < -.085+.5*max(0, y)*.6 or (abs(x) > .085 and z < .0 and y > .0): kill.append(v)
    q = noise.noise(Vector((x*28, y*28, z*16))); r2 = noise.noise(Vector((x*70, y*70, z*30))); fade = max(0, min(1, (z+.07)/.11))
    v.co *= 1+(.075*max(-.2, q)+.022*r2)*fade-.045*(1-fade)
bmesh.ops.delete(bm, geom=kill, context="VERTS"); bm.to_mesh(hair.data); bm.free(); head.append(hair)
for s in (-1, 1):
    head.append(cyl("cup", HC+Vector((s*.125, .0, -.012)), .056, .042, mat("#e4e0d6", .5), D, (0, R(90), 0), 28)); head.append(cyl("cush", HC+Vector((s*.105, .0, -.012)), .05, .026, BLK, D, (0, R(90), 0), 24))
    head.append(tube("ring", [HC+Vector((s*.1475, .036*math.cos(a), -.012+.036*math.sin(a))) for a in [2*math.pi*i/16 for i in range(16)]], .004, CYAN, D, res=1, cyclic=True, steps=2))
head.append(tube("band", [HC+Vector((.137*math.cos(a), -.005, .0+.172*math.sin(a))) for a in [math.pi*i/12 for i in range(13)]], .014, mat("#e4e0d6", .5), D, res=4))
join(head, "anim_head", (0, Y-.01, 1.25))

# ------------------------------------------------------------------ etagere experience : MyIntranet, concession, RTE
P = "props"
box("sh", (-2.0, 2.36, 1.42), (1.55, .28, .035), OAK, P)
for x in (-2.55, -1.45): box("shb", (x, 2.42, 1.35), (.025, .14, .12), BLK, P)
box("shled", (-2.0, 2.44, 1.398), (1.4, .02, .008), mat("#ffd9a0", 1, 9), P, 0)
tab = Vector((-2.46, 2.36, 1.575)); tl = R(-12)
box("tab", tab, (.42, .018, .27), BLK, P, .008, (tl, 0, 0)); quad("screen_intranet", tab+Vector((0, -.0105, .0)), .395, .245, (1, 0, 0), (0, math.sin(-tl), math.cos(tl)), mat("#7cc6e6", 1, 1.4))
box("tabst", (-2.46, 2.41, 1.51), (.12, .015, .16), GRY, P, .004, (R(20), 0, 0))
cx, cy, cz = -1.95, 2.33, 1.4375; RED = mat("#c93b2e", .35)
box("car", (cx, cy, cz+.055), (.36, .155, .05), RED, P, .02, seg=4)
v = [(-.12, -.068, 0), (.09, -.068, 0), (.09, .068, 0), (-.12, .068, 0), (-.08, -.056, .05), (.03, -.056, .05), (.03, .056, .05), (-.08, .056, .05)]
f = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]
bevel(mesh("cab", v, f, mat("#10202c", .2), P, True, (cx, cy, cz+.076)), .008); box("roof", (cx-.025, cy, cz+.128), (.105, .11, .008), RED, P, .004)
for x in (-.11, .11):
    for y in (-.072, .072): cyl("wh", (cx+x, cy+y, cz+.032), .032, .026, BLK, P, (R(90), 0, 0), 20); cyl("hub", (cx+x, cy+y*1.19, cz+.032), .017, .004, GRY, P, (R(90), 0, 0), 12)
for y in (-.05, .05): sph("hl", (cx+.176, cy+y, cz+.06), (.008, .014, .01), mat("#fff1cf", 1, 6), P, 10)
def pylon(x, y, z, H):
    m = mat("#b9c4cf", .5); w = lambda t: .075*(1-t)**1.4+.012; r = .0042
    def pt(sx, sy, t): return (x+sx*w(t), y+sy*w(t), z+t*H)
    lv = [0, .22, .42, .6, .76, .9, 1]
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)): tube("p", [pt(sx, sy, t) for t in lv], r, m, P, False, 1)
    for a, b in zip(lv[:-1], lv[1:]):
        for p, q in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            tube("p", [pt(*p, a), pt(*q, b)], r*.7, m, P, False, 0); tube("p", [pt(*q, a), pt(*p, b)], r*.7, m, P, False, 0)
    for t, L in ((.6, .13), (.76, .16), (.9, .11)):
        for s in (-1, 1):
            tube("p", [(x, y, z+t*H+.03), (x+s*L, y, z+t*H)], r, m, P, False, 1); tube("p", [(x, y, z+t*H), (x+s*L, y, z+t*H)], r, m, P, False, 1)
            cyl("iso", (x+s*L, y, z+t*H-.02), .007, .035, mat("#2dd4bf", .3, .6), P, n=8)
pylon(-1.46, 2.35, 1.4375, .5)
# meuble bas
box("cabn", (-2.0, 2.27, .36), (1.4, .42, .6), WAL, P); box("cabl", (-2.0, 2.27, .03), (1.3, .36, .06), BLK, P)
for x in (-2.35, -1.65): box("cabd", (x, 2.052, .36), (.66, .02, .54), WAL, P); box("cabh", (x*1.0+(.24 if x < -2 else -.24), 2.037, .36), (.014, .014, .16), BRASS, P, .004)
for i, (h, H) in enumerate(zip(("#c4523c", "#e9e4da", "#24586b", "#d8b04c", "#2f7d4f", "#e6733a", "#7d8796"), (.24, .21, .26, .22, .25, .2, .23))): box("bb", (-2.55+i*.043, 2.28, .665+H/2), (.038, .17, H), mat(h, .8), P, .004)
lathe("pot2", [(.075, 0), (.1, .16), (.09, .16), (.085, .14), (.001, .135)], (-1.52, 2.25, .66), mat("#c96f4a", .8), P); leaves((-1.52, 2.25, .79), 17, .36, .042, P, mat("#3b8a55", .7), 1)

# ------------------------------------------------------------------ baie serveur : 6 groupes de competences
rx, ry = 2.15, 2.12
for s in (-1, 1):
    for y in (1.82, 2.42): box("rp", (rx+s*.38, y, 1.0), (.05, .05, 2.0), BLK, P)
    box("rs", (rx+s*.385, ry, 1.0), (.018, .58, 1.9), DRK, P)
box("rt", (rx, ry, 1.99), (.82, .66, .04), BLK, P); box("rb", (rx, ry, .04), (.82, .66, .08), BLK, P); box("rbk", (rx, 2.42, 1.0), (.76, .02, 1.9), BLK, P)
for i, (lab, col) in enumerate(zip(("LANGAGES", "FRONT", "BACK", "DONNÉES", "IA", "OUTILS"), DOTS)):
    z = 1.79-i*.305; box("u", (rx, 2.1, z), (.7, .56, .27), DRK, P, .01); cm = mat(col, .5, 4)
    box("ust", (rx-.325, 1.814, z), (.018, .012, .22), cm, P, .004)
    text("ulab", lab, (rx-.29, 1.817, z+.045), .062, mat(col, .5, 2.2), P, (R(90), 0, 0))
    for k in range(9): box("vent", (rx-.27+k*.026, 1.817, z-.055), (.012, .008, .08), BLK, P, 0)
    for k in range(2): box("bay", (rx+.1+k*.14, 1.816, z-.05), (.125, .012, .1), mat("#3a4352", .5), P, .004); box("bayh", (rx+.1+k*.14, 1.807, z-.085), (.07, .008, .01), GRY, P, .002)
    for k in range(6): empty("led_%d_%d" % (i, k), (rx+.06+k*.045, 1.811, z+.065))

# ------------------------------------------------------------------ 6 niches projets (mur gauche, face a +X)
CW, CH, y0, z0, xf = .6, .58, -.6, .88, -2.66
for c in range(4): box("nv", (-2.83, y0+c*CW, z0+CH), (.348, .034, 2*CH+.036), OAK, P)
for r in range(3): box("nh", (-2.83, y0+1.5*CW, z0+r*CH), (.34, 3*CW+.03, .03), OAK, P)
box("nb", (-2.99, y0+1.5*CW, z0+CH), (.015, 3*CW, 2*CH), mat("#3f7088", .9), P, 0)
def cell(i): c, r = i % 3, 1-i//3; return Vector((-2.8, y0+(c+.5)*CW, z0+r*CH+.015))
for i in range(6): box("nled", cell(i)+Vector((.10, 0, CH-.036)), (.018, .42, .008), mat("#ffd9a0", 1, 11), P, 0)
def base(c): return cyl("bs", c+Vector((0, 0, .015)), .11, .03, WAL, P, n=32)
c = cell(0); pts = []
for i in range(40):
    t = 2*math.pi*i/40; pts.append((16*math.sin(t)**3/16*.125, (13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t))/16*.125))
v = [(-.035, a, b) for a, b in pts]+[(.035, a, b) for a, b in pts]; n = 40
f = [tuple(range(n)), tuple(range(2*n-1, n-1, -1))]+[(i, n+i, n+(i+1) % n, (i+1) % n) for i in range(n)]
hz = c+Vector((0, 0, .2)); ht = bevel(mesh("heart", v, f, mat("#e2506a", .45), P, True, hz), .022, 4)
bm = bmesh.new(); bm.from_mesh(ht.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ht.data); bm.free()
join([base(c), ht, box("x1", hz+Vector((.036, 0, .015)), (.012, .1, .032), WHT, P, .004), box("x2", hz+Vector((.0355, 0, .015)), (.0125, .0315, .1), WHT, P, .004), cyl("st", c+Vector((0, 0, .05)), .008, .06, BRASS, P)], "proj_carepathia", c)
c = cell(1); EM = mat("#2fae7e", .4)
join([base(c), box("lk", c+Vector((0, 0, .125)), (.085, .21, .17), EM, P, .025, seg=4), tube("sk", [c+Vector((0, a, b)) for a, b in ((-.065, .19), (-.065, .29), (-.05, .345), (0, .365), (.05, .345), (.065, .29), (.065, .19))], .016, GRY, P, res=4), cyl("kh", c+Vector((.044, 0, .14)), .02, .006, BLK, P, (0, R(90), 0)), box("kh2", c+Vector((.044, 0, .108)), (.006, .014, .05), BLK, P, 0)], "proj_locksafer", c)
c = cell(2); o = [box("bsb", c+Vector((0, 0, .015)), (.2, .4, .03), WAL, P)]
for k, (h, col) in enumerate(zip((.1, .17, .13, .24, .32), DOTS)): o.append(box("bar", c+Vector((0, -.14+k*.07, .03+h/2)), (.055, .05, h), mat(col, .5, .25), P, .008))
join(o, "proj_dashboard-alternance", c)
c = cell(3); q = c+Vector((0, 0, .215)); o = [base(c), box("ph", q, (.022, .19, .38), BLK, P, .02, seg=4)]; join(o, "proj_kzn-street", c)
quad("screen_phone", q+Vector((.0125, 0, 0)), .17, .355, (0, 1, 0), (0, 0, 1), mat("#5fd4c4", 1, 1.5))
c = cell(4); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=.135); ic = bmesh.new(); bmesh.ops.create_icosphere(ic, subdivisions=1, radius=1)
rm = Matrix.Rotation(.35, 3, "Y") @ Matrix.Rotation(.2, 3, "Z"); piv = [rm @ v.co.normalized() for v in ic.verts]; ic.free()
for fc in bm.faces: fc.smooth = True; fc.material_index = int(max(fc.calc_center_median().normalized().dot(p) for p in piv) > .936)
me = bpy.data.meshes.new("ball"); bm.to_mesh(me); bm.free(); me.materials.append(mat("#f2efe8", .5)); me.materials.append(mat("#15181e", .5))
bo = bpy.data.objects.new("ball", me); C.collection.objects.link(bo); bo.location = c+Vector((0, 0, .165)); bo["atlas"] = P
join([base(c), bo], "proj_analyse-video-football", c)
c = cell(5); LIL = mat("#9b7be0", .8); o = [base(c)]
v = [(sx*.055*t, sy*.115*t, z) for t, z in ((1, .03), (1.06, .27)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
bg = mesh("bag", v, [(0, 3, 2, 1), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], LIL, P, True, c); sd = bg.modifiers.new("s", "SOLIDIFY"); sd.thickness = .006; bevel(bg, .003); o.append(bg)
for s in (-1, 1): o.append(tube("hd", [c+Vector((s*.057, a, b)) for a, b in ((-.05, .25), (-.05, .33), (0, .38), (.05, .33), (.05, .25))], .006, WHT, P, res=2))
o.append(cyl("tag", c+Vector((.06, 0, .15)), .035, .004, WHT, P, (0, R(90), 0))); join(o, "proj_miaulis", c)

# ------------------------------------------------------------------ coin contact : fauteuil, toque, diplome
def grp(fn, loc, ang):
    before = set(bpy.data.objects); fn(); M = Matrix.Translation(loc) @ Matrix.Rotation(ang, 4, "Z"); C.view_layer.update()
    for o in set(bpy.data.objects)-before: o.matrix_world = M @ o.matrix_world
def armchair():
    m = mat("#d08a3e", .95, fabric=True)
    box("a1", (0, 0, .28), (.62, .62, .2), m, P, .05, seg=4); box("a2", (0, -.03, .42), (.56, .6, .13), m, P, .05, seg=4); box("a3", (0, .3, .62), (.72, .17, .78), m, P, .07, (R(-10), 0, 0), 4)
    for s in (-1, 1): box("a4", (s*.36, .0, .4), (.14, .66, .42), m, P, .06, seg=4)
    for x in (-.28, .28):
        for y in (-.26, .26): cyl("al", (x, y, .09), .016, .18, WAL, P, n=12, r2=.022)
    box("cu", (.02, .13, .63), (.36, .12, .34), mat("#24586b", .95, fabric=True), P, .055, (R(-14), R(6), 0), 4)
grp(armchair, (-2.4, -1.75, 0), R(118))
tx, ty = -1.68, -1.12
cyl("tt", (tx, ty, .5), .29, .03, OAK, P, n=40); cyl("tp", (tx, ty, .26), .018, .46, BLK, P); cyl("tb", (tx, ty, .02), .17, .02, BLK, P, n=32)
z = .515
for i, (h, w, d) in enumerate((("#24586b", .27, .2), ("#c4523c", .25, .185), ("#e9e4da", .23, .17))): box("b", (tx-.06, ty+.05, z+.02), (w, d, .036), mat(h, .8), P, .005, (0, 0, .5+i*.14)); z += .038
NV = mat("#1a2436", .8)
lathe("cap1", [(.075, 0), (.08, .055), (.001, .06)], (tx-.06, ty+.05, z), NV, P); box("cap2", (tx-.06, ty+.05, z+.062), (.23, .23, .01), NV, P, .003, (0, 0, .3)); cyl("cap3", (tx-.06, ty+.05, z+.07), .009, .008, BRASS, P, n=12)
tube("tas", [(tx-.06, ty+.05, z+.071), (tx+.0, ty-.03, z+.073), (tx+.035, ty-.077, z+.066), (tx+.038, ty-.08, z-.01)], .004, BRASS, P, res=1); cyl("tas2", (tx+.038, ty-.08, z-.03), .009, .045, BRASS, P, n=10, r2=.005)
cyl("dip", (tx+.13, ty-.13, .542), .024, .24, WHT, P, (R(90), 0, R(50)), 20); cyl("dipr", (tx+.13, ty-.13, .542), .0258, .03, mat("#c93b2e", .5), P, (R(90), 0, R(50)), 20)
lx, ly = -2.72, -.98
cyl("fl", (lx, ly, .015), .15, .03, BLK, P, n=32); cyl("flp", (lx, ly, .78), .011, 1.5, BRASS, P)
lathe("fls", [(.2, 0), (.13, .26), (.126, .26), (.196, 0)], (lx, ly, 1.42), mat("#ffe2b8", .9, 1.6), P, 36); sph("flb", (lx, ly, 1.53), (.04,)*3, mat("#ffd9a0", 1, 40), P, 12)

# ------------------------------------------------------------------ lumieres
def area(name, loc, target, size, power, col):
    l = bpy.data.lights.new(name, "AREA"); l.size = size; l.energy = power; l.color = col; o = bpy.data.objects.new(name, l); C.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat("-Z", "Y").to_euler(); o["atlas"] = "none"
area("L_moon", (.3, 2.75, 2.3), (-.2, .2, .4), 1.6, 38, (.45, .66, 1)); area("L_fill", (1.2, -2.6, 2.9), (-.6, 1.2, .8), 3.2, 62, (.62, .76, 1)); area("L_warm", (-.75, 1.93, 1.31), (-.6, 1.8, .7), .1, 9, (1, .7, .4)); area("L_rack", (1.6, .7, 1.9), (2.15, 1.9, 1), .7, 9, (.6, .85, 1)); area("L_niche", (-1.3, .3, 2.5), (-2.8, .3, 1.4), .8, 12, (1, .84, .66)); area("L_shelf", (-1.8, 1.1, 2.5), (-2, 2.35, 1.5), .5, 9, (1, .86, .7))
def point(name, loc, r, power, col):
    l = bpy.data.lights.new(name, "POINT"); l.shadow_soft_size = r; l.energy = power; l.color = col; o = bpy.data.objects.new(name, l); C.collection.objects.link(o); o.location = loc; o["atlas"] = "none"
point("L_floorlamp", (lx+.02, ly, 1.36), .1, 16, (1, .72, .42)); point("L_floorlamp_up", (lx+.02, ly, 1.8), .1, 9, (1, .72, .42))
for i in range(6): point("L_n%d" % i, cell(i)+Vector((.12, 0, .5)), .05, 1.3, (1, .82, .6))
W = S.world or bpy.data.worlds.new("W"); S.world = W; W.use_nodes = True
bgn = next(n for n in W.node_tree.nodes if n.type == "BACKGROUND"); bgn.inputs[0].default_value = (.05, .09, .17, 1); bgn.inputs[1].default_value = .55

# ------------------------------------------------------------------ cameras = etapes du site
CAMS = {"hero": ((-1.45, -1.25, 1.85), (.05, 1.75, 1.05), 38), "experience": ((-1.45, .15, 1.72), (-1.98, 2.36, 1.52), 36), "competences": ((1.2, -1.0, 1.4), (2.13, 1.85, 1.02), 40), "projets": ((-.35, .1, 1.62), (-2.8, .3, 1.46), 36), "contact": ((-.2, -.35, 1.5), (-2.05, -1.42, .72), 40)}
for k, (p, t, fov) in CAMS.items():
    cd = bpy.data.cameras.new("cam_"+k); cd.sensor_fit = "VERTICAL"; cd.angle = R(fov); o = bpy.data.objects.new("cam_"+k, cd); C.collection.objects.link(o)
    o.location = p; o.rotation_euler = (Vector(t)-Vector(p)).to_track_quat("-Z", "Y").to_euler(); o["atlas"] = "none"
S.camera = bpy.data.objects["cam_hero"]
S.render.engine = "CYCLES"; S.cycles.samples = 48; S.cycles.use_denoising = True; S.cycles.sample_clamp_indirect = 4
S.view_settings.view_transform = "AgX"
try: S.view_settings.look = "AgX - Medium High Contrast"
except TypeError: pass
S.view_settings.exposure = .75
S.render.resolution_x, S.render.resolution_y = 1280, 800
FINE = ("tab", "car", "cab", "roof", "wh", "hub", "p", "iso", "cap", "tas", "dip", "ust", "ulab", "bays", "b")
for o in bpy.data.objects:
    n = o.name.split(".")[0].rstrip("0123456789")
    if o.name.startswith("proj_") or (o.get("atlas") == P and n in FINE and o.name.split(".")[0] not in ("cabn", "cabl", "cabd", "cabh")): o["atlas"] = "fine"
    o["td"] = {"anim_head": 1.8, "anim_hand_L": 1.8, "anim_hand_R": 1.8, "torso": 1.3, "hood": 1.4, "mug": 1.6}.get(o.name, 1.0)
C.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "chambre.blend"))
print("OK objets", len(bpy.data.objects), "tris", sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in bpy.data.objects if o.type == "MESH"))
