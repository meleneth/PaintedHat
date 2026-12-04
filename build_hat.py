"""Run inside Blender 4.x or 5.x: blender -b -t 2 --python build_hat.py -- /path/to/hat.blend"""
import bpy, math, sys, os
from pathlib import Path
from mathutils import Vector, Quaternion
ROOT=Path(__file__).resolve().parent
OUT=Path(sys.argv[sys.argv.index('--')+1]).resolve() if '--' in sys.argv and len(sys.argv)>sys.argv.index('--')+1 else ROOT/'PaintedHat.blend'
# New dedicated scene; do not run this in an unsaved production project.
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
S=240.0

def pt(x,y,z=0): return ((x-624)/S,(790-y)/S,z)
# pixel-space anatomical skeleton, local Z points toward viewer.
spec=[('ROOT',(624,930),(624,785),None,False),('BRIM.center',(624,890),(624,790),'ROOT',True),('BRIM.L',(624,890),(310,830),'BRIM.center',True),('BRIM.L.follow',(310,830),(135,810),'BRIM.L',True),('BRIM.R',(624,890),(930,830),'BRIM.center',True),('BRIM.R.follow',(930,830),(1090,810),'BRIM.R',True),('CROWN.lean',(624,790),(575,575),'ROOT',True),('CROWN.follow',(575,575),(530,345),'CROWN.lean',True),('CURL',(530,345),(650,170),'CROWN.follow',True),('CURL.follow',(650,170),(815,205),'CURL',True),('TIP',(815,205),(930,370),'CURL.follow',True)]
arm=bpy.data.armatures.new('Painted Hat Skeleton'); rig=bpy.data.objects.new('HAT • Pose Controls',arm); scene.collection.objects.link(rig); bpy.context.view_layer.objects.active=rig; rig.select_set(True); rig.show_in_front=True; arm.display_type='STICK'
bpy.ops.object.mode_set(mode='EDIT')
for name,h,t,parent,deform in spec:
 b=arm.edit_bones.new(name); b.head=pt(*h); b.tail=pt(*t); b.align_roll(Vector((0,0,1))); b.use_deform=deform
 if parent: b.parent=arm.edit_bones[parent]
 b.use_connect=False
bpy.ops.object.mode_set(mode='POSE')
manual=arm.collections.new('01 • Animator controls'); secondary=arm.collections.new('02 • Automatic follow-through')
for b in arm.bones:
 (secondary if b.name.endswith('.follow') else manual).assign(b)
for p in rig.pose.bones:
 p.rotation_mode='XYZ'; p.lock_rotation=(True,True,False); p.lock_location=(True,True,True); p.lock_scale=(True,True,True)
 p.bone.color.palette='THEME04' if p.name.endswith('.follow') else 'THEME03'
root=rig.pose.bones['ROOT']; root.lock_location=(False,False,True); root.lock_scale=(False,False,True); root.bone.color.palette='THEME01'
for k,v,lo,hi,desc in [('Elasticity',0.65,0,1.4,'Counter-bend and recovery strength'),('Idle',0.18,0,1,'Procedural breathing and tip flutter amplitude'),('Tempo',1.0,0.1,3,'Procedural motion speed')]:
 root[k]=v; root.id_properties_ui(k).update(min=lo,max=hi,description=desc)
# A pose-driven elastic response, plus phase-offset motion; no simulation or bake required.
def drive(name,source,gain,amp,phase):
 p=rig.pose.bones[name]; f=p.driver_add('rotation_euler',2); d=f.driver; d.type='SCRIPTED'
 v=d.variables.new(); v.name='bend'; v.type='TRANSFORMS'; t=v.targets[0]; t.id=rig; t.bone_target=source; t.transform_type='ROT_Z'; t.transform_space='LOCAL_SPACE'
 for label,prop in [('elastic','Elasticity'),('idle','Idle'),('tempo','Tempo')]:
  v=d.variables.new(); v.name=label; v.type='SINGLE_PROP'; v.targets[0].id=rig; v.targets[0].data_path=f'pose.bones["ROOT"]["{prop}"]'
 d.expression=f'{gain}*elastic*bend + {amp}*idle*sin(frame*0.13*tempo+{phase})'
 p.lock_rotation=(True,True,True)
drive('BRIM.L.follow','BRIM.L',-.48,.22,0.8); drive('BRIM.R.follow','BRIM.R',-.48,.22,2.8); drive('CROWN.follow','CROWN.lean',-.58,.25,0.0); drive('CURL.follow','CURL',-.72,.38,1.7)
secondary.is_visible=False
bpy.ops.object.mode_set(mode='OBJECT')
# Shared grid and identical weights across all texture layers. No differential seam drift.
art=bpy.data.collections.new('Artwork • original pigment'); scene.collection.children.link(art)
segments={n:(h,t) for n,h,t,_,deform in spec if deform}

def dist(x,y,h,t):
 dx=t[0]-h[0]; dy=t[1]-h[1]; u=max(0,min(1,((x-h[0])*dx+(y-h[1])*dy)/(dx*dx+dy*dy))); return math.hypot(x-h[0]-u*dx,y-h[1]-u*dy)
def smooth(a,b,v):
 u=max(0,min(1,(v-a)/(b-a))); return u*u*(3-2*u)
def weights(x,y):
 seam=760+.00022*(x-610)**2; brim=smooth(seam-100,seam+95,y); result={}
 for names,blend in [([n for n in segments if n.startswith('BRIM')],brim),([n for n in segments if not n.startswith('BRIM')],1-brim)]:
  vals=[(n,dist(x,y,*segments[n])) for n in names]; closest=min(d for n,d in vals); vals=[(n,math.exp(-((d*d-closest*closest)/(2*85**2)))) for n,d in vals]; total=sum(v for n,v in vals)
  for n,v in vals: result[n]=blend*v/total
 result={n:v for n,v in result.items() if v>0.0001}; total=sum(result.values()); return {n:v/total for n,v in result.items()}
N=48; verts=[pt(i*1248/N,j*1248/N) for j in range(N+1) for i in range(N+1)]; faces=[]
for j in range(N):
 for i in range(N):
  a=j*(N+1)+i; faces.append((a,a+N+1,a+N+2,a+1))
W=[weights(i*1248/N,j*1248/N) for j in range(N+1) for i in range(N+1)]
for layer,z in [('tip',0),('curl',.008),('crown',.016),('brim',.024)]:
 mesh=bpy.data.meshes.new(layer+' • deformation grid'); mesh.from_pydata([(x,y,z) for x,y,_ in verts],[],faces); mesh.update(); uv=mesh.uv_layers.new(name='Artwork UV')
 for poly in mesh.polygons:
  for li in poly.loop_indices:
   idx=mesh.loops[li].vertex_index; uv.data[li].uv=(idx%(N+1)/N,1-(idx//(N+1))/N)
 obj=bpy.data.objects.new('ART • '+layer,mesh); art.objects.link(obj); obj.parent=rig; obj.hide_select=True
 for name in segments:
  group=obj.vertex_groups.new(name=name)
  for i,w in enumerate(W):
   if name in w: group.add([i],w[name],'REPLACE')
 mod=obj.modifiers.new('Soft skeletal deformation','ARMATURE'); mod.object=rig; mod.use_deform_preserve_volume=False
 mat=bpy.data.materials.new('Pigment • '+layer)
 if bpy.app.version < (5,0,0): mat.use_nodes=True
 nodes=mat.node_tree.nodes; nodes.clear(); links=mat.node_tree.links
 tex=nodes.new('ShaderNodeTexImage'); tex.image=bpy.data.images.load(str(ROOT/'textures'/f'{layer}.png')); tex.image.pack(); tex.interpolation='Linear'; tex.extension='CLIP'; tex.location=(-500,100)
 em=nodes.new('ShaderNodeEmission'); em.location=(-230,120); trans=nodes.new('ShaderNodeBsdfTransparent'); trans.location=(-230,-80); mix=nodes.new('ShaderNodeMixShader'); mix.location=(0,80); out=nodes.new('ShaderNodeOutputMaterial'); out.location=(220,80)
 links.new(tex.outputs['Color'],em.inputs['Color']); links.new(tex.outputs['Alpha'],mix.inputs[0]); links.new(trans.outputs[0],mix.inputs[1]); links.new(em.outputs[0],mix.inputs[2]); links.new(mix.outputs[0],out.inputs['Surface']); mesh.materials.append(mat)
 if hasattr(mat,'surface_render_method'): mat.surface_render_method='DITHERED'
 elif hasattr(mat,'blend_method'): mat.blend_method='HASHED'
# Camera looks straight down +Z, orthographic 2D puppet stage.
camdata=bpy.data.cameras.new('2D stage'); cam=bpy.data.objects.new('2D stage',camdata); scene.collection.objects.link(cam); cam.location=(0,.65,12); cam.rotation_euler=(0,0,0); camdata.type='ORTHO'; camdata.ortho_scale=7.6; scene.camera=cam
scene.render.engine='CYCLES'; scene.cycles.samples=16; scene.render.film_transparent=True; scene.render.resolution_x=1080; scene.render.resolution_y=1080; scene.render.resolution_percentage=100; scene.render.image_settings.file_format='PNG'; scene.render.image_settings.color_mode='RGBA'; scene.render.fps=24; scene.view_settings.view_transform='Standard'; scene.frame_start=1; scene.frame_end=96
# A small authored acting cycle. All rotations are in the image plane.
poses=[(1,0,0,0,0,0,0,1,1),(13,-9,10,-8,7,-12,0,1.04,.96),(25,15,-17,14,-8,13,.12,.95,1.07),(37,-22,28,-17,15,-25,-.12,1.10,.87),(49,10,-8,10,-10,15,.30,.90,1.12),(61,-7,15,-8,8,-12,.04,1.03,.96),(73,4,-5,4,-4,8,0,1,1),(96,0,0,0,0,0,0,1,1)]
for f,lean,curl,tip,left,right,lift,sx,sy in poses:
 for name,angle in [('CROWN.lean',lean),('CURL',curl),('TIP',tip),('BRIM.L',left),('BRIM.R',right)]:
  p=rig.pose.bones[name]; p.rotation_euler.z=math.radians(angle); p.keyframe_insert(data_path='rotation_euler',index=2,frame=f,group=name)
 root.location.y=lift; root.scale.x=sx; root.scale.y=sy; root.keyframe_insert(data_path='location',frame=f,group='ROOT'); root.keyframe_insert(data_path='scale',frame=f,group='ROOT')
action=rig.animation_data.action; action.name='DEMO • Curious hat / recoil / recovery'; action.use_fake_user=True
for f,label in [(1,'Neutral'),(13,'Anticipation'),(25,'Curious'),(37,'Compression'),(49,'Pop'),(73,'Settle')]: scene.timeline_markers.new(label,frame=f)
# Start at neutral with demo active. Unlink action in Action Editor to animate freely.
scene.frame_set(1); bpy.context.view_layer.objects.active=rig; rig.select_set(True); bpy.ops.object.mode_set(mode='POSE'); arm.bones.active=arm.bones['ROOT']
if bpy.app.version >= (5,0,0):
 for p in rig.pose.bones: p.select=(p.name=='ROOT')
else:
 for b in arm.bones: b.select=(b.name=='ROOT')
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   sp=area.spaces.active; sp.region_3d.view_rotation=Quaternion((1,0,0,0)); sp.region_3d.view_perspective='ORTHO'; sp.region_3d.view_location=(0,.65,0); sp.region_3d.view_distance=8; sp.shading.type='MATERIAL'; sp.overlay.show_floor=False; sp.overlay.show_axis_x=False; sp.overlay.show_axis_y=False
bpy.ops.wm.save_as_mainfile(filepath=str(OUT)); print('Saved',OUT)
