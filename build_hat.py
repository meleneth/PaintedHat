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
# Subdivide the original curved rest spine without changing its silhouette.
spine_points=[(624,790),(600,682),(575,575),(552,460),(530,345),(590,257),(650,170),(732,187),(815,205),(872,287),(930,370)]
spine_names=['CROWN.lean','SPINE.01','CROWN.follow','SPINE.03','CURL','SPINE.05','CURL.follow','SPINE.07','SPINE.08','TIP']
spec=spec[:6]+[(name,spine_points[i],spine_points[i+1],spine_names[i-1] if i else 'ROOT',True) for i,name in enumerate(spine_names)]
def automatic(name):
 return name.endswith('.follow') or name.startswith('SPINE.')
arm=bpy.data.armatures.new('Painted Hat Skeleton'); rig=bpy.data.objects.new('HAT • Pose Controls',arm); scene.collection.objects.link(rig); bpy.context.view_layer.objects.active=rig; rig.select_set(True); rig.show_in_front=True; arm.display_type='STICK'
bpy.ops.object.mode_set(mode='EDIT')
for name,h,t,parent,deform in spec:
 b=arm.edit_bones.new(name); b.head=pt(*h); b.tail=pt(*t); b.align_roll(Vector((0,0,1))); b.use_deform=deform
 if parent: b.parent=arm.edit_bones[parent]
 b.use_connect=False
bpy.ops.object.mode_set(mode='POSE')
manual=arm.collections.new('01 • Animator controls'); secondary=arm.collections.new('02 • Automatic follow-through')
for b in arm.bones:
 (secondary if automatic(b.name) else manual).assign(b)
for p in rig.pose.bones:
 p.rotation_mode='XYZ'; p.lock_rotation=(True,True,False); p.lock_location=(True,True,True); p.lock_scale=(True,True,True)
 p.bone.color.palette='THEME04' if automatic(p.name) else 'THEME03'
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
# Animator-level winding controls; spatial phase makes the curvature travel.
for k,v,lo,hi,desc in [
 ('Winding',0.12,0,1.5,'Traveling serpentine bend amplitude'),
 ('Wave phase',0.0,-20,20,'Spatial wave offset, radians'),
 ('Coil',0.0,-1,1,'Gather or unfurl the upper spine'),
 ('Spring',0.0,-1,1,'Signed elastic compression or extension'),
 ('Gaze',0.0,-1,1,'Distributed inquisitive lean')]:
 root[k]=v; root.id_properties_ui(k).update(min=lo,max=hi,description=desc)
# Replace old crown counter-bends with distributed curvature. Brim drivers remain.
for i,name in enumerate(spine_names):
 if not automatic(name): continue
 p=rig.pose.bones[name]
 if name in ('CROWN.follow','CURL.follow'): p.driver_remove('rotation_euler',2)
 d=p.driver_add('rotation_euler',2).driver; d.type='SCRIPTED'
 for label,prop in [('w','Winding'),('phase','Wave phase'),('coil','Coil'),('spring','Spring'),('gaze','Gaze'),('tempo','Tempo'),('elastic','Elasticity'),('idle','Idle')]:
  v=d.variables.new(); v.name=label; v.type='SINGLE_PROP'; v.targets[0].id=rig; v.targets[0].data_path=f'pose.bones["ROOT"]["{prop}"]'
 u=i/(len(spine_names)-1)
 # Lower spine resists bending; upper spine has greater freedom.
 amp=.10+.24*u
 # Tighten the existing clockwise hook, while lower spine bends against it.
 curl=[0,.10,.15,.12,0,-.35,-.48,-.42,-.30,0][i]
 spring_gain=[0,.30,.32,-.30,0,-.22,.25,-.20,.12,0][i]
 d.expression=f'{amp}*(w+0.15*idle)*sin(frame*0.19*tempo+phase-{i}*0.90)+({curl})*coil+({spring_gain})*spring*elastic-{.08*(1-u)}*gaze'
 p.lock_rotation=(True,True,True)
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
# Strike-specific skin: the wide brim is planted, with a soft collar
# connection only near the central crown. All artwork layers use the same map.
def strike_weights(x,y,base):
 outer=smooth(125,235,abs(x-624))*smooth(570,715,y)
 bottom=smooth(750,840,y)
 anchor=max(outer,bottom)
 brim={n:v for n,v in base.items() if n.startswith('BRIM')}
 total=sum(brim.values())
 if total<1e-10:
  brim={'BRIM.center':1.0}; total=1.0
 result={n:(1-anchor)*base.get(n,0.0)+anchor*brim.get(n,0.0)/total for n in segments}
 assert abs(sum(result.values())-1)<1e-6
 if anchor==1:
  assert all(result[n]==0 for n in spine_names)
 return result
root['Brim plant']=0.0
root.id_properties_ui('Brim plant').update(min=0,max=1,description='Isolate brim skin and suppress its follow-through during strike')
for name in ('BRIM.L.follow','BRIM.R.follow'):
 d=next(f.driver for f in rig.animation_data.drivers if f.data_path==f'pose.bones["{name}"].rotation_euler' and f.array_index==2)
 v=d.variables.new(); v.name='plant'; v.type='SINGLE_PROP'; v.targets[0].id=rig; v.targets[0].data_path='pose.bones["ROOT"]["Brim plant"]'
 d.expression=f'(1-plant)*({d.expression})'
N=48; verts=[pt(i*1248/N,j*1248/N) for j in range(N+1) for i in range(N+1)]; faces=[]
for j in range(N):
 for i in range(N):
  a=j*(N+1)+i; faces.append((a,a+N+1,a+N+2,a+1))
W=[weights(i*1248/N,j*1248/N) for j in range(N+1) for i in range(N+1)]
W_plant=[strike_weights(i*1248/N,j*1248/N,W[j*(N+1)+i]) for j in range(N+1) for i in range(N+1)]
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
 # Blend weights before skinning; zero influence preserves the original hop rig.
 for name in segments:
  alt=obj.vertex_groups.new(name='PLANT.'+name)
  for i,w in enumerate(W_plant):
   if w[name]>0: alt.add([i],w[name],'REPLACE')
  mix=obj.modifiers.new('Plant • '+name,'VERTEX_WEIGHT_MIX')
  mix.vertex_group_a=name; mix.vertex_group_b=alt.name
  mix.mix_mode='SET'; mix.mix_set='ALL'
  mix.default_weight_a=0.0; mix.default_weight_b=0.0
  mix.mask_constant=0.0
  d=mix.driver_add('mask_constant').driver; d.type='AVERAGE'
  v=d.variables.new(); v.name='plant'; v.type='SINGLE_PROP'; v.targets[0].id=rig; v.targets[0].data_path='pose.bones["ROOT"]["Brim plant"]'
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
camdata=bpy.data.cameras.new('2D stage'); cam=bpy.data.objects.new('2D stage',camdata); scene.collection.objects.link(cam); cam.location=(0,.65,12); cam.rotation_euler=(0,0,0); camdata.type='ORTHO'; camdata.ortho_scale=10.5; scene.camera=cam
scene.render.engine='CYCLES'; scene.cycles.samples=16; scene.render.film_transparent=True; scene.render.resolution_x=1080; scene.render.resolution_y=1080; scene.render.resolution_percentage=100; scene.render.image_settings.file_format='PNG'; scene.render.image_settings.color_mode='RGBA'; scene.render.fps=24; scene.view_settings.view_transform='Standard'; scene.frame_start=1; scene.frame_end=192
# Strike override: solve the local bend angles from an authored world-space
# tangent profile. Unlike rotating the entire crown, this makes the tip lead.
# Angles are measured counterclockwise from image-right in the XY plane.
strike_profiles=[
 (96,0.0,[90]*10),
 (108,.70,[105,110,115,110,90,55,15,-25,-55,-65]),
 (120,1.0,[110,120,125,115,90,50,5,-35,-60,-65]),
 (130,1.0,[115,125,125,115,85,45,0,-35,-55,-55]),
 (135,1.0,[115,125,125,115,85,45,0,-35,-55,-55]),
 (136,1.0,[110,115,105,85,55,20,0,0,0,0]),
 (138,1.0,[85,65,45,25,12,5,0,0,0,0]),
 (141,1.0,[80,60,40,25,12,5,0,0,0,0]),
 (145,1.0,[95,90,80,65,45,20,-5,-25,-45,-55]),
 (151,.75,[100,105,105,90,60,35,0,-30,-50,-60]),
 (159,.35,[90,95,100,85,60,35,0,-25,-45,-55]),
 (170,0.0,[90]*10)]
# Use a non-driven parent-independent override channel. Each automatic bone
# blends its existing driver with a solved local angle; manual bones get the
# same blend through their demo keyframes.
root['Strike blend']=0.0
root.id_properties_ui('Strike blend').update(min=0,max=1,description='Blend into authored strike tangent profile')
rest_heading=[math.atan2(a[1]-b[1],b[0]-a[0]) for a,b in zip(spine_points,spine_points[1:])]
def local_angles(headings):
 delta=[math.radians(h)-r for h,r in zip(headings,rest_heading)]
 return [delta[0]]+[delta[i]-delta[i-1] for i in range(1,len(delta))]
for i,name in enumerate(spine_names):
 if not automatic(name): continue
 prop=f'Strike angle {i:02d}'
 root[prop]=0.0
 d=next(f.driver for f in rig.animation_data.drivers if f.data_path==f'pose.bones["{name}"].rotation_euler' and f.array_index==2)
 for label,key in [('strikeblend','Strike blend'),('strikeangle',prop)]:
  v=d.variables.new(); v.name=label; v.type='SINGLE_PROP'; v.targets[0].id=rig; v.targets[0].data_path=f'pose.bones["ROOT"]["{key}"]'
 d.expression=f'(1-strikeblend)*({d.expression})+strikeblend*strikeangle'

# Eight-second acting study: heavy brim, spring-loaded body, snake-like crown.
# frame, x, lift, squash-y, lean, curl, tip, brim L/R, winding, coil, spring, gaze, phase
poses=[
 (1,-1.25,0,1,0,0,0,0,0,.15,0,0,0,0),
 (9,-1.25,0,.78,-9,12,-8,12,-12,.26,.2,-.8,0,.2),
 (13,-1.12,.22,1.16,-12,-14,8,-9,9,.42,-.15,.9,.2,.6),
 (19,-.80,.78,1.04,-8,9,-15,-6,6,.55,0,.3,.2,1.1),
 (25,-.48,0,.74,9,-14,18,15,-15,.42,.2,-1,.2,1.6),
 (29,-.48,0,1.10,-5,8,-12,-6,6,.32,0,.7,.2,2),
 (35,-.48,0,.80,-10,13,-5,10,-10,.30,.2,-.8,.3,2.2),
 (39,-.28,.25,1.18,-14,-12,9,-10,10,.45,-.15,1,.4,2.6),
 (45,.18,1.0,1.04,-9,10,-18,-8,8,.55,0,.3,.4,3),
 (51,.60,0,.72,10,-16,20,17,-17,.46,.2,-1,.4,3.4),
 (55,.60,0,1.12,-7,10,-12,-7,7,.38,0,.7,.3,3.8),
 (63,.60,0,1,0,0,0,0,0,.22,0,0,0,4),
 (75,.60,0,1.03,15,-22,24,8,2,.35,-.15,0,-.8,4.5),
 (86,.60,0,1.04,-19,15,-25,-3,-10,.40,-.2,0,1,5.4),
 (96,.60,0,.98,-10,-10,19,5,-5,.30,.1,-.1,.6,6),
 (108,.60,0,1,12,24,-17,0,0,.22,.55,-.4,.8,6.6),
 (120,.60,0,1,23,32,-26,0,0,.12,1,-.95,1,7),
 (130,.60,0,1,26,38,-30,0,0,.08,1,-1,1,7.3),
 (135,.60,0,1,29,40,-32,0,0,.05,1,-1,1,7.5),
 (138,.60,0,1,-48,-28,20,0,0,.55,-.85,1,1,8),
 (141,.60,0,1,-53,-19,10,0,0,.65,-1,.8,1,8.6),
 (145,.60,0,1,-30,20,-27,0,0,.65,.25,-.8,1,9),
 (151,.60,0,1,10,-20,16,0,0,.55,.1,.65,.4,10),
 (159,.60,0,1,-12,12,-12,0,0,.36,.1,-.4,.3,11),
 (170,.60,0,1.03,6,-6,5,-3,3,.23,0,.2,0,12),
 (182,.60,0,1,0,0,0,0,0,.15,0,0,0,12.5),
 (192,.60,0,1,0,0,0,0,0,.15,0,0,0,13)]
for f,x,lift,sy,lean,curl,tip,left,right,w,coil,spring,gaze,phase in poses:
 for name,angle in [('CROWN.lean',lean),('CURL',curl),('TIP',tip),('BRIM.L',left),('BRIM.R',right)]:
  p=rig.pose.bones[name]; p.rotation_euler.z=math.radians(angle); p.keyframe_insert(data_path='rotation_euler',index=2,frame=f,group=name)
 root.location.x=x
 # Preserve the root's ground contact during squash/stretch; local Y is vertical.
 root.location.y=lift
 root.scale.x=1/math.sqrt(sy); root.scale.y=sy
 root.keyframe_insert(data_path='location',frame=f,group='ROOT')
 root.keyframe_insert(data_path='scale',frame=f,group='ROOT')
 for prop,value in [('Winding',w),('Coil',coil),('Spring',spring),('Gaze',gaze),('Wave phase',phase)]:
  root[prop]=value; root.keyframe_insert(data_path=f'["{prop}"]',frame=f,group='Spine performance')
# Plant before the strike and release after recoil, not during either hop.
for f,plant in [(1,0.0),(96,0.0),(108,1.0),(159,1.0),(170,0.0),(192,0.0)]:
 root['Brim plant']=plant; root.keyframe_insert(data_path='["Brim plant"]',frame=f,group='Strike profile')
# Capture manual FK before inserting replacement keys, so the hops are unchanged.
manual_samples={}
for f,blend,headings in strike_profiles:
 scene.frame_set(f)
 manual_samples[f]={name:rig.pose.bones[name].rotation_euler.z for name in spine_names if not automatic(name)}
for f,blend,headings in strike_profiles:
 angles=local_angles(headings)
 root['Strike blend']=blend; root.keyframe_insert(data_path='["Strike blend"]',frame=f,group='Strike profile')
 for i,name in enumerate(spine_names):
  if automatic(name):
   prop=f'Strike angle {i:02d}'
   root[prop]=angles[i]; root.keyframe_insert(data_path=f'["{prop}"]',frame=f,group='Strike profile')
  elif blend>0:
   p=rig.pose.bones[name]; p.rotation_euler.z=(1-blend)*manual_samples[f][name]+blend*angles[i]
   p.keyframe_insert(data_path='rotation_euler',index=2,frame=f,group=name)
# Ensure the override is zero throughout the first act, including before frame 96.
root['Strike blend']=0.0; root.keyframe_insert(data_path='["Strike blend"]',frame=1,group='Strike profile')
action=rig.animation_data.action; action.name='DEMO • Spring hops / curious gaze / serpent strike'; action.use_fake_user=True
for f,label in [(1,'Ready'),(9,'Load spring'),(19,'Hop one'),(25,'Thump'),(45,'Hop two'),(51,'Heavy landing'),(75,'Inspect left'),(86,'Inspect right'),(108,'Gather coil'),(135,'Hold tension'),(138,'STRIKE'),(145,'Recoil'),(182,'Settled')]: scene.timeline_markers.new(label,frame=f)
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
