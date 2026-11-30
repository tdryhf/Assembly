import bpy, sys
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
print('ENGINES', [e.identifier for e in type(sc.render).bl_rna.properties['engine'].enum_items] if 'engine' in type(sc.render).bl_rna.properties else '')
import addon_utils
print('cycles loaded', 'cycles' in bpy.context.preferences.addons)
sc.render.engine='CYCLES'
p=bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type='OPTIX'
try: p.refresh_devices()
except Exception as e: print('refresh',e); p.get_devices()
print([(d.name,d.type,d.use) for d in p.devices])
print('views', [v.name for v in sc.view_settings.bl_rna.properties['view_transform'].enum_items][:20])
m=bpy.data.materials.new('m'); 
try: m.use_nodes=True
except Exception as e: print(e)
nt=m.node_tree
print([n.bl_idname for n in nt.nodes])
pb=[n for n in nt.nodes if n.bl_idname=='ShaderNodeBsdfPrincipled'][0]
print([i.name for i in pb.inputs])
print('cyc props', [x for x in dir(sc.cycles) if 'denois' in x or 'adaptive' in x or 'light_tree' in x or 'guiding' in x])
print('has comp group', hasattr(sc,'compositing_node_group'), hasattr(sc,'node_tree'))
print('mesh sharp', hasattr(bpy.types.Mesh,'set_sharp_from_angle'))
print('view looks', [v.name for v in sc.view_settings.bl_rna.properties['look'].enum_items][:30])
o=bpy.data.objects.new('e',None); sc.collection.objects.link(o)
o.keyframe_insert('location',frame=1)
act=o.animation_data.action
print('action', act, hasattr(act,'fcurves'), act.slots[:], o.animation_data.action_slot)
from bpy_extras import anim_utils
print([x for x in dir(anim_utils) if 'channelbag' in x])
bag=anim_utils.action_ensure_channelbag_for_slot(act,o.animation_data.action_slot)
print(bag, [ (f.data_path,f.array_index) for f in bag.fcurves])
print('kp interp enum', [(e.identifier,e.value) for e in bpy.types.Keyframe.bl_rna.properties['interpolation'].enum_items][:5])
for t in ['ShaderNodeTexNoise','ShaderNodeTexWave','ShaderNodeTexVoronoi','ShaderNodeBevel','ShaderNodeAmbientOcclusion','ShaderNodeMix','ShaderNodeValToRGB','ShaderNodeMapping']:
    n=nt.nodes.new(t); print(t,[i.name+':'+i.type for i in n.inputs][:14],[i.name for i in n.outputs])
