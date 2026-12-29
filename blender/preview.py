import bpy, sys, os
out = sys.argv[sys.argv.index("--")+1]; names = sys.argv[sys.argv.index("--")+2:]
p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices()
for d in p.devices: d.use = d.type != "CPU"
S = bpy.context.scene; S.cycles.device = "GPU"; S.cycles.samples = 24; S.render.resolution_percentage = 60
for n in names:
    S.camera = bpy.data.objects["cam_"+n]; S.render.filepath = os.path.join(out, n+".png"); bpy.ops.render.render(write_still=True)
