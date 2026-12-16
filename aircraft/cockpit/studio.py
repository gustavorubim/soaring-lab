"""Blender 4.5 material review of the actual exported X-Plane cockpit.

Run with Python + bpy from the repo root. Outputs are offline renders. The
portable .blend contains a preview pose, not the simulator's animation rig.
"""
import sys
from pathlib import Path
from math import radians
import bpy
from mathutils import Matrix, Vector

repo=Path(__file__).resolve().parents[2]
aircraft=repo/'aircraft/JS3'
out=repo/'dist/cockpit'
out.mkdir(parents=True,exist_ok=True)
up='open' in sys.argv
preview='draft' in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=5 if preview else 7 if 'review' in sys.argv else 12
scene.cycles.adaptive_threshold=.04
scene.cycles.max_bounces=4
scene.cycles.use_denoising=True
scene.render.threads_mode='FIXED'
scene.render.threads=8
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.world=bpy.data.worlds.new('Studio sky')
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.27,.34,.45,1)
scene.render.image_settings.file_format='PNG'
scene.render.resolution_percentage=50 if preview else 65 if 'review' in sys.argv else 100
scene.unit_settings.system='METRIC'
scene.unit_settings.length_unit='MILLIMETERS'

def material(name,tex,normal=None,lit=None):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    link=mat.node_tree.links.new
    shader=nodes.get('Principled BSDF')
    def node(kind,x,y):
        n=nodes.new('ShaderNode'+kind)
        n.location=(x,y)
        return n
    def image(path,y):
        n=node('TexImage',-1230,y)
        n.image=bpy.data.images.load(str(path))
        return n
    color=image(tex,680)
    if name=='XCSoar field capture':
        uv=node('TexCoord',-1940,680)
        m=node('Mapping',-1650,680)
        m.inputs['Scale'].default_value=(.986,.935,1)
        m.inputs['Location'].default_value=(.007,.032,0)
        link(uv.outputs['UV'],m.inputs[0])
        link(m.outputs[0],color.inputs[0])
    link(color.outputs[0],shader.inputs['Base Color'])
    if normal:
        maps=image(normal,160)
        maps.image.colorspace_settings.name='Non-Color'
        maps.image.alpha_mode='CHANNEL_PACKED'
        channels=node('SeparateColor',-890,100)
        link(maps.outputs[0],channels.inputs[0])
        link(channels.outputs[2],shader.inputs['Metallic'])
        gloss=node('Math',-490,210)
        gloss.operation='SUBTRACT'
        gloss.inputs[0].default_value=1
        link(maps.outputs['Alpha'],gloss.inputs[1])
        link(gloss.outputs[0],shader.inputs['Roughness'])
        combine=node('CombineColor',-680,-140)
        for i in (0,1):link(channels.outputs[i],combine.inputs[i])
        combine.inputs[2].default_value=1
        nm=node('NormalMap',-440,-140)
        link(combine.outputs[0],nm.inputs['Color'])
        link(nm.outputs[0],shader.inputs['Normal'])
    if name=='Instrument glass':
        shader.inputs['Transmission Weight'].default_value=1
        shader.inputs['IOR'].default_value=1.42
        # Thin sheet approximation, with no distortion of display lettering.
        mix=node('MixShader',265,300)
        clear=node('BsdfTransparent',-30,600)
        spec=node('BsdfAnisotropic',-255,780)
        spec.inputs['Roughness'].default_value=.07
        mix.inputs[0].default_value=.032
        link(clear.outputs[0],mix.inputs[1])
        link(spec.outputs[0],mix.inputs[2])
        link(mix.outputs[0],nodes['Material Output'].inputs[0])
    elif lit or not normal:
        emit=image(lit,-470) if lit else color
        link(emit.outputs[0],shader.inputs['Emission Color'])
        shader.inputs['Emission Strength'].default_value=.32 if normal else .75
        if not normal:shader.inputs['Roughness'].default_value=.25
    return mat

assets=aircraft/'objects'
body=material('Cockpit finishes',assets/'cockpit.png',assets/'cockpit_NML.png',assets/'cockpit_LIT.png')
glass=material('Instrument glass',assets/'cockpit_glass.png',assets/'cockpit_glass_NML.png')
lcd=material('Avionics',aircraft/'RES_DCU.png',lit=aircraft/'RES_DCU_LIT.png')
screen=material('XCSoar field capture',repo/'docs/cookbook/xc-fix.jpg')
values=dict(acf_num_engines=1,master_on=int(up),status=4 if up else 0,
            dial_mode=1,battery_percent=95,mast_switch=int(up),avionics_power_on=1,
            total_energy_audio_on=1,mag_psi=98,total_energy_fpm=234,
            com1_frequency_hz_833=122800,com1_standby_frequency_hz_833=124825,
            transponder_code=1200,airspeed_kts_pilot=120/1.852,
            altitude_ft_pilot=2097/.3048,barometer_setting_in_hg_pilot=29.92)
values['battery_on[0]']=1
for i,v in enumerate([2,0,9,7,1,2,0,1,4,1,0,9,8,10,1,2,1,3,4,5]):
    values[f'digits[{i}]']=v
def value(key):return values.get(key.split('/')[-1],0)
def read(path,title,mat):
    pts,idx=[],[]
    stack=[(Matrix.Identity(4),True,'')]
    draw=True
    panels=False
    groups={}
    lines=path.read_text().splitlines()
    for index,line in enumerate(lines):
        if not line:continue
        op,*args=line.split()
        if op=='VT':
            row=list(map(float,args))
            pts.append((Vector(row[:3]),Vector(row[3:6]),row[6:8]))
        if op.startswith('IDX'):idx.extend(map(int,args))
        matrix,active,part=stack[-1]
        if op=='ANIM_begin':stack.append(stack[-1])
        if op=='ANIM_end':stack.pop()
        if op=='ANIM_hide' and float(args[0])<=value(args[2])<=float(args[1]):
            stack[-1]=(matrix,False,part)
        if op=='ANIM_trans':
            stack[-1]=(matrix@Matrix.Translation(Vector(tuple(map(float,args[:3])))),active,part)
        if op=='ANIM_rotate_begin':
            axis=tuple(map(float,args[:3]))
            key=args[3]
            reading=value(key)
            keys=[]
        if op=='ANIM_rotate_key':keys.append(tuple(map(float,args)))
        if op=='ANIM_rotate_end':
            if lines[index+1].startswith('ANIM_keyframe_loop '):
                reading%=float(lines[index+1].split()[1])
            angle=keys[0][1] if reading<keys[0][0] else keys[-1][1]
            for (a,lo),(b,hi) in zip(keys,keys[1:]):
                if a<=reading<b:
                    angle=lo+(hi-lo)*(reading-a)/(b-a)
                    break
            stack[-1]=(matrix@Matrix.Rotation(radians(angle),4,axis),active,key.split('/')[-1])
        if op=='ANIM_rotate':
            x,y,z,a,b,lo,hi=map(float,args[:7])
            t=min(1,max(0,(value(args[7])-lo)/(hi-lo)))
            kind=args[7].split('/')[-1]
            stack[-1]=(matrix@Matrix.Rotation(radians(a+t*(b-a)),4,(x,y,z)),active,kind)
        if op=='ATTR_draw_enable':draw=True
        if op=='ATTR_draw_disable':draw=False
        if op=='ATTR_cockpit':panels=True
        if op=='ATTR_no_cockpit':panels=False
        if op!='TRIS' or not active or not draw:continue
        first,count=map(int,args)
        key='XCSoar' if panels else title+(' / '+part if part else '')
        verts,faces,norms,uv,finish=groups.setdefault(key,([],[],[],[],screen if panels else mat))
        ids={}
        for k in range(first,first+count,3):
            face=[]
            for i in idx[k:k+3][::-1]:
                if i not in ids:
                    ids[i]=len(verts)
                    v,n,st=pts[i]
                    verts.append(matrix@v)
                    norms.append(matrix.to_3x3()@n)
                face.append(ids[i])
                uv.extend(pts[i][2])
            faces.append(face)
    for label,(vertices,faces,normals,uv,finish) in groups.items():
        mesh=bpy.data.meshes.new(label)
        mesh.from_pydata(vertices,[],faces)
        mesh.materials.append(finish)
        mesh.uv_layers.new().data.foreach_set('uv',uv)
        mesh.polygons.foreach_set('use_smooth',[True]*len(faces))
        mesh.normals_split_custom_set_from_vertices(normals)
        mesh.update()
        scene.collection.objects.link(bpy.data.objects.new(label,mesh))

read(assets/'cockpit.obj','Airframe',body)
read(assets/'cockpit_glass.obj','Optics',glass)
read(aircraft/'JS3_RES_cockpit.obj','Instruments',lcd)
center=Vector((0,.185,1.009))
rot=Matrix.Rotation(radians(-18),3,'X')
def local(p):return center+rot@Vector(p)
def point(obj,target):
    z=(obj.location-local(target)).normalized()
    x=(rot@Vector((0,1,0))).cross(z).normalized()
    obj.rotation_euler=Matrix((x,z.cross(x),z)).transposed().to_euler()
def light(name,xyz,w,h,energy,color):
    data=bpy.data.lights.new(name,'AREA')
    data.energy=energy
    data.color=color
    data.shape='RECTANGLE'
    data.size,data.size_y=w,h
    o=bpy.data.objects.new(name,data)
    scene.collection.objects.link(o)
    o.location=local(xyz)
    point(o,(-.065,0,0))
light('Canopy daylight',(-.44,.38,.33),.43,.14,5.4,(1,.925,.82))
light('Starboard strip',(.38,.14,.25),.13,.48,3.1,(.73,.86,1))
light('Overhead softbox',(-.05,.165,.47),.6,.065,2.2,(.95,.97,1))
def camera(name,eye,target,width):
    data=bpy.data.cameras.new(name)
    data.lens=36*(Vector(eye)-Vector(target)).length/width
    data.clip_start=.006
    o=bpy.data.objects.new(name,data)
    scene.collection.objects.link(o)
    o.location=local(eye)
    point(o,target)
    return o
shots={'master':camera('Master switch',(-.071,.048,.14),(-.156,-.006,.007),.088),
       'vario':camera('Total energy',(.064,.018,.16),(.103,.022,.007),.095),
       'keys':camera('Computer keys',(.054,-.042,.207),(0,-.089,.009),.186),
       'panel':camera('Panel',(.028,.018,.555),(0,-.031,0),.506),
       'encoder':camera('Power controller',(-.047,-.026,.17),(-.106,-.053,.007),.112)}
scene.camera=shots['panel']
if 'save' in sys.argv:
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(out/('JS3-'+('on' if up else 'off')+'.blend')),compress=True)
for shot,cam in shots.items():
    if shot not in sys.argv:continue
    scene.camera=cam
    scene.render.resolution_x,scene.render.resolution_y=(2560,1800) if shot=='panel' else (1640,1440)
    scene.render.filepath=str(out/(shot+('-on' if up else '-off')+('-draft' if preview else '')+'.png'))
    bpy.ops.render.render(write_still=True)
