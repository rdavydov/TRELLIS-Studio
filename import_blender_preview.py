"""Render an optional thumbnail from the private, already imported scene."""
from pathlib import Path
import bpy
import sys
from mathutils import Vector

job = Path(sys.argv[sys.argv.index('--')+1])
scene = bpy.context.scene
meshes = [o for o in scene.objects if o.type == 'MESH' and len(o.data.vertices)]
points = [o.matrix_world @ Vector(corner) for o in meshes for corner in o.bound_box]
low = Vector(tuple(min(p[i] for p in points) for i in range(3)))
high = Vector(tuple(max(p[i] for p in points) for i in range(3)))
size = high - low
for obj in list(scene.objects):
    if obj.type in ('CAMERA','LIGHT'): bpy.data.objects.remove(obj,do_unlink=True)
scene.render.engine='CYCLES'
scene.cycles.device='CPU'; scene.cycles.samples=8
scene.render.resolution_x=400; scene.render.resolution_y=400; scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.world=bpy.data.worlds.new('Studio import');scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.12,.15,.13,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.65
center=(low+high)/2; extent=max(size)
bpy.ops.object.camera_add(location=center+Vector((.9,-1.5,.7)).normalized()*extent*2.25)
camera=bpy.context.object;camera.rotation_euler=(center-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.type='ORTHO';camera.data.ortho_scale=extent*1.45;scene.camera=camera
for offset,power,scale in [((2,-3,4),140,3),((-3,-1,2),90,2),((0,3,3),180,2)]:
    bpy.ops.object.light_add(type='AREA',location=center+Vector(offset)*extent)
    light=bpy.context.object;light.data.energy=power*extent*extent;light.data.shape='DISK';light.data.size=scale*extent
    light.rotation_euler=(center-light.location).to_track_quat('-Z','Y').to_euler()

scene.render.filepath = str(job/'input.pending.png')
bpy.ops.render.render(write_still=True)
