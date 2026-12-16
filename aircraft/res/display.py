"""Generate the animated RES display, labelled mast switch and power encoder."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from math import radians, cos, sin
root = Path(__file__).resolve().parents[1] / 'JS3'
base = (root.parent/'cockpit/surface.obj').read_text()
base = base.replace('TEXTURE JS3_cockpit_texture.png','TEXTURE RES_DCU.png\nTEXTURE_LIT RES_DCU_LIT.png')
verts, indices, commands = [], [], []
atlas=Image.new('RGB',(4096,4096),'#071521')
draw=ImageDraw.Draw(atlas)
def cell(i):
    x,y=(i%6)*340,(i//6)*80
    return (x+2,y+2,x+336,y+77)
small=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',30)
digits=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',45)
def quad(x,y,z,w,h,box):
    l,t,r,b=box
    k=len(verts)+4
    a=radians(18)
    for u,v,dx,dy in [(l,b,-1,-1),(r,b,1,-1),(r,t,1,1),(l,t,-1,1)]:
        xx=x+w*.5*dx
        yy=y+h*.5*dy
        zz=z-.009
        pos=(xx,.185+cos(a)*yy+sin(a)*zz,1.009-sin(a)*yy+cos(a)*zz)
        verts.append('VT '+' '.join(f'{q:.8f}' for q in (*pos,0,sin(a),cos(a),u/4096,1-v/4096)))
    commands.append(f'TRIS {len(indices)+6} 6')
    indices.extend([k,k+2,k+1,k,k+3,k+2])

ref='soaringlab/res/'
def row(n,field,choices,start,step,color):
    for i,text in enumerate(choices):
        lo=-1 if not i else (i-.5)*step
        hi=99999 if i==len(choices)-1 else (i+.5)*step
        # OBJ8 drawing starts enabled. A show alone draws every LCD value.
        commands.extend(['ANIM_begin',f'ANIM_hide -100000 {lo-.00001} {ref}{field}',
                        f'ANIM_hide {hi} 100000 {ref}{field}'])
        # The RES controller sits immediately left of the portrait computer.
        crop=cell(start+i)
        l,t,r,b=crop
        draw.rectangle(crop,'#091722')
        if field!='status':
            # One pack state in the simulator. Align all three live quantities.
            title,limit={'battery_percent':('HV',20),'rpm':('RPM',50),'kw':('kW',40)}[field]
            tint='#ffad53' if field=='battery_percent' and i<=4 else color
            draw.text((l+12,t+33),title,font=small,anchor='lm',fill='#bdd0dd')
            draw.text((r-12,t+31),text,font=digits,anchor='rm',fill=tint)
            for j in range(20):
                x=l+9+16*j
                draw.rectangle((x,b-14,x+12,b-6),'#293e4c')
                fraction=min(1,20*i/limit-j)
                if fraction>0:draw.rectangle((x,b-14,x+round(12*fraction),b-6),tint)
        if field=='status':
            draw.rectangle(crop,'#123142')
            draw.line([(l+10,b-9),(l+68,b-9)],'#becbd4',5)
            raised=i in (3,4,5,6)
            tip=(l+29,t+16) if raised else (l+67,b-14)
            draw.line([(l+29,b-10),tip],'#d8e0e5',6)
            if raised:draw.line([(l+10,t+28),(l+48,t+5)],'#c4fcff',4)
            draw.text((l+201,t+39),text,font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',32),anchor='mm',
                      fill='#aff577' if i in (2,4,5) else color)
        quad(-.106,-.0415-n*.009,.00785,.047,.009,crop)
        commands.append('ANIM_end')

commands.extend(['ANIM_begin','ANIM_hide -1 0.5 '+ref+'status'])
row(0,'status',['OFF','SELF TEST','STANDBY','EXTENDING','READY','MOTOR','RETRACTING','SET IDLE'],0,1,'#ffcc57')
row(1,'battery_percent',[f'{x}%' for x in range(0,101,5)],8,5,'#67f3bf')
row(2,'rpm',[str(x*100) for x in range(51)],29,100,'#e9f5ff')
row(3,'kw',[str(x) for x in range(51)],80,1,'#8dd6fc')
commands.extend(['ANIM_end','ATTR_draw_disable'])
for x,y,w,h,name,tip in [
    (-.160,-.009,.022,.031,ref+'master','RES master power'),
    (-.106,-.030,.043,.018,ref+'pylon','RES mast - extend or retract at idle'),
    (-.122,-.080,.015,.014,ref+'source','Select DIAL at idle - press again with throttle idle for AXIS')]:
    commands.append('ATTR_manip_command hand '+name+' '+tip)
    quad(x,y,.026,w,h,(0,0,1,1))
# Native X-Plane knob manipulator supports scrolling and directional clicks.
commands.append('ATTR_manip_command_knob rotate_large '+ref+'power_up '+ref+'power_down RES power - scroll to turn, left to reduce, right to increase')
quad(-.106,-.082,.024,.018,.018,(0,0,1,1))
commands.extend(['ATTR_manip_none','ATTR_draw_enable'])

def badge(n,word,x,y,z,width,height,color='#e3e7e9'):
    left=20+320*(n%10)
    top=3030+120*(n//10)
    area=(left,top,left+310,top+110)
    draw.rectangle(area,'#0b1014')
    face=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',77)
    draw.text((left+155,top+54),word,font=face,fill=color,anchor='mm')
    quad(x,y,z,width,height,area)

badge(0,'EXT',-.120,-.030,.007,.011,.0052,'#a6edce')
badge(1,'RET',-.092,-.030,.007,.011,.0052)
# Source key, physically separate from the rotating rim, works even with a
# USB throttle parked at full. The percentage is the request, RPM is measured.
for i,title in enumerate(['AXIS','DIAL']):
    commands.extend(['ANIM_begin',f'ANIM_hide {1-i} {1-i} '+ref+'dial_mode'])
    badge(2+i,title,-.122,-.080,.0083,.012,.005,'#ffc663' if not i else '#80faca')
    commands.append('ANIM_end')
for i in range(21):
    commands.extend(['ANIM_begin',f'ANIM_hide -1 {(i-.5)/20-.000001} '+ref+'power_setting',
                     f'ANIM_hide {(i+.5)/20} 2 '+ref+'power_setting'])
    badge(i+4,f'{i*5}%',-.090,-.080,.0075,.0115,.005,'#b0efff')
    commands.append('ANIM_end')

def export(name):
    commands.append('ATTR_draw_disable')
    for x,y,w,h,name_,tip in [
        (-.030,-.091,.058,.028,'soaringlab/panel/page','Flight or systems page'),
        (.030,-.091,.058,.028,'soaringlab/panel/xcsoar','Open XCSoar'),
        (0,-.055,.108,.025,'soaringlab/panel/drain','Systems page only: toggle wing water'),
        (-.107,.068,.017,.019,'sim/electrical/battery_1_toggle','Instrument battery'),
        (-.181,.005,.016,.014,'sim/systems/avionics_toggle','Avionics'),
        (0,.100,.058,.014,'soaringlab/glide/prepare','Prepare neutral glide'),
        (.085,.069,.016,.023,'sim/systems/total_energy_audio_toggle','Vario audio on / off'),
        (.099,-.072,.050,.022,'soaringlab/lift/toggle','Practice lift - click in a glide to activate or return to markers'),
        (.104,.067,.018,.016,'sim/flight_controls/canopy_toggle','Canopy'),
        (.124,.067,.016,.016,'sim/flight_controls/glider_all_release','Release launch cable')]:
        commands.append('ATTR_manip_command hand '+name_+' '+tip)
        depth=.013 if name_ in ('soaringlab/panel/page','soaringlab/panel/xcsoar','soaringlab/glide/prepare') else .026
        quad(x,y,depth,w,h,(0,0,1,1))
    commands.extend(['ATTR_manip_none','ATTR_draw_enable'])
    obj=base.replace('POINT_COUNTS 4 0 0 6',f'POINT_COUNTS {len(verts)+4} 0 0 {len(indices)+6}')
    obj=obj.replace('IDX 0','\n'.join(verts)+'\nIDX 0',1)
    obj=obj.replace('ANIM_begin','\n'.join('IDX '+str(i) for i in indices)+'\n\nANIM_begin',1)
    obj=obj.replace('ATTR_no_cockpit\nANIM_end','ATTR_no_cockpit\n'+'\n'.join(commands)+'\nANIM_end')
    assert obj.count('ANIM_begin')==obj.count('ANIM_end')
    (root/name).write_text(obj,encoding='ascii',newline='\n')

def text(x,y,s,h,color='#eef7ff'):
    draw.text((x,y),s,fill=color,font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',h),anchor='mm')

# Match the substrate of each LCD even at the mip margins of moving glyphs.
for row_id,(bg,fg) in enumerate([('#0a2135','white'),('#102134','white'),
                                 ('#102134','white'),('#102134','#ddf7ff'),('#071521','white')]):
    top=3450+row_id*125
    draw.rectangle((0,top,1200,top+124),bg)
    for n,c in enumerate('0123456789+-'):
        text(100*n+50,top+60,c,107,fg)
def number(x,y,fields,h,spacing=None):
    w=h*.65
    row_id=0 if y>0 else 1 if x>0 else 4 if h>.015 else 3 if fields[0]==10 else 2
    top=3450+row_id*125
    for i,f in enumerate(fields):
        xx=x+(i-(len(fields)-1)*.5)*(spacing or w)
        for n in (range(10,12) if f==13 else range(10)):
            key=f'soaringlab/panel/digits[{f}]'
            commands.extend(['ANIM_begin',f'ANIM_hide -2 {n-.5} {key}',f'ANIM_hide {n+.5} 15 {key}'])
            quad(xx,y,.0078 if row_id==0 else .00785,w,h,(100*n+10,top+2,100*n+90,top+122))
            commands.append('ANIM_end')

def lcd(cx,cy,diam,tx,ty,radius,windows):
    # A continuous surface, including the live glyphs. Raised digit cards
    # would cast little rectangular shadows under oblique lighting.
    start=len(indices)
    a=radians(18)
    k=len(verts)+4
    half=.018
    scale=2*radius/diam
    for j in range(64):
        t=radians(j*360/64)
        u,v=cos(t),sin(t)
        for d in (diam/2,half/max(abs(u),abs(v))):
            yy=cy+v*d
            pos=(cx+u*d,.185+cos(a)*yy-sin(a)*.0012,1.009-sin(a)*yy-cos(a)*.0012)
            verts.append('VT '+' '.join(f'{q:.8f}' for q in (*pos,0,sin(a),cos(a),(tx+u*d*scale)/4096,1-(ty-v*d*scale)/4096)))
        i,l=k+2*j,k+2*((j+1)%64)
        indices.extend((i,l+1,l,i,i+1,l+1))
    commands.append(f'TRIS {start+6} 384')
    edges={cx-half,cx+half}
    levels={cy-half,cy+half}
    for x,y,fields,h in windows:
        edges.update((x-len(fields)*h*.325,x+len(fields)*h*.325))
        levels.update((y-h/2,y+h/2))
    def spans(values):
        ordered=sorted(values)
        return zip(ordered,ordered[1:])
    for l,r in spans(edges):
        for b,t in spans(levels):
            u,v=(l+r)/2,(b+t)/2
            if any(abs(u-x)<len(f)*h*.325 and abs(v-y)<h/2 for x,y,f,h in windows):continue
            quad(u,v,.0078,r-l,t-b,(tx+(l-cx)*scale,ty-(t-cy)*scale,tx+(r-cx)*scale,ty-(b-cy)*scale))
    for args in windows:number(*args)

def pointer(cx,cy,ref_name,keys,tip,base,width,heading=False):
    """Rotate a tapered pointer about the normal of the raked instrument glass."""
    a=radians(18)
    pivot=(cx,.185+cos(a)*cy-.00086*sin(a),1.009-sin(a)*cy-.00086*cos(a))
    pos=' '.join(f'{n:.9f}' for n in pivot)
    commands.extend(['ANIM_begin',f'ANIM_trans {pos} {pos} 0 0 none',
                     f'ANIM_rotate_begin 0 {sin(a):.9f} {cos(a):.9f} {ref_name}'])
    commands.extend(f'ANIM_rotate_key {v:.7f} {degrees:g}' for v,degrees in keys)
    commands.append('ANIM_rotate_end')
    # Clockwise triangles. The thin contrasting edge is part of the pointer,
    # so no background rectangle ever sweeps across the fine scale.
    k=len(verts)+4
    start=len(indices)
    for size,col in [(0,'#061321'),(1,'#ff9e33'),(2,'#fff9cc')]:
        u=3360+size*180
        draw.rectangle((u-70,75,u+70,215),col)
        for d,w in [(tip-size*width*.29,0),(base+size*width*.13,-width*(1-size*.37)),
                    (base+size*width*.13,width*(1-size*.37))]:
            x,y=(w,d) if heading else (-d,w)
            z=size*.000035
            coords=(x,y*cos(a)+z*sin(a),-y*sin(a)+z*cos(a),0,sin(a),cos(a),u/4096,1-145/4096)
            verts.append('VT '+' '.join(f'{q:.9f}' for q in coords))
        indices.extend([k,k+2,k+1])
        k+=3
    commands.extend([f'TRIS {start+6} 9','ANIM_end'])


def instruments(res=False):
    commands.extend(['ANIM_begin','ANIM_hide 0 0 sim/cockpit2/switches/avionics_power_on'])
    # Zero at nine o'clock. Positive total energy moves up into the cyan arc.
    x,y,r=2570,540,495
    draw.ellipse((x-r,y-r,x+r,y+r),'#071421',outline='#364d60',width=9)
    draw.ellipse((x-327,y-327,x+327,y+327),'#0a2135',outline='#34506a',width=5)
    for i in range(-25,26):
        t=radians(5.4*i)
        co,si=cos(t),sin(t)
        major=i%5==0
        ink='#73ead7' if i>0 else '#ffbb70' if i<0 else '#ffffff'
        if i:
            draw.arc((x-477,y-477,x+477,y+477),180+5.4*i-2.71,180+5.4*i+2.71,ink,width=11)
        inner=409 if major else 441
        draw.line([(x-co*470,y-si*470),(x-co*inner,y-si*inner)],ink if major else '#c8dce8',width=12 if major else 6)
        if major:text(x-co*369,y-si*369,str(abs(i//5)),73,'#f2faff')
    text(x,y-233,'TE   m/s',60,'#87f5e2')
    text(x,y+34,'ALT   m',51,'#abcbe1')
    draw.line((x-160,y-6,x+160,y-6),'#537089',4)
    draw.ellipse((x+31,y-89,x+53,y-67),'white')
    text(x+397,y-100,'+',77,'#73ead7')
    text(x+397,y+100,'\u2212',77,'#ffbb70')
    lcd(.101,.024,.0556,x,y,r,[(.0953,.0309,[13,14],.0106),
                               (.1092,.0309,[15],.0106),
                               (.101,.0166,[0,1,2,3],.0092)])
    limit=5/.00508
    pointer(.101,.024,'sim/cockpit2/gauges/indicators/total_energy_fpm',
            [(-100000,135),(-limit,135),(0,0),(limit,-135),(100000,-135)],.0271,.02245,.0023)
    # Three aligned readouts. No decorative scales with no data source.
    draw.rectangle((2090,1170,2840,2140),'#102134')
    for yy,label_,accent in [(1266,'IAS   km/h','#8ff5dd'),(1540,'MAG   deg','#9edfff'),(1823,'LOCAL','#d0c9ff')]:
        draw.rounded_rectangle((2134,yy-29,2154,yy+180),8,accent)
        text(2540,yy,label_,58,accent)
        if yy!=1823:draw.line((2190,yy+202,2790,yy+202),'#456078',4)
    for yy in (1945,1995):draw.ellipse((2534,yy,2550,yy+16),'white')
    quad(.099,-.052,.0078,.051,.066,(2090,1170,2840,2140))
    number(.104,-.034,[4,5,6],.013)
    number(.104,-.0529,[10,11,12],.013)
    # Keep the clock when training is off. With training on, use the same
    # area for the actual plugin state, even when XCSoar fills the centre.
    key='soaringlab/lift/indication'
    commands.extend(['ANIM_begin',f'ANIM_hide 0.5 20 {key}'])
    number(.0965,-.0736,[16,17],.0104)
    number(.112,-.0736,[18,19],.0104)
    commands.append('ANIM_end')
    for i,(title,value) in enumerate([
            ('PRACTICE','MARKERS'),('INHIBIT','GROUND'),('INHIBIT','MOTOR'),
            ('INHIBIT','LOW AGL'),('INHIBIT','SPEED'),('INHIBIT','NO DATA'),
            ('LIFT ON','NEUTRAL'),('LIFT ON','UPDRAFT'),('LIFT ON','SINK'),
            ('INHIBIT','CEILING')],1):
        l,t=5+598*((i-1)%5),2350+300*((i-1)//5)
        area=(l,t,l+590,t+285)
        draw.rectangle(area,'#102134')
        text(l+295,t+64,title,78,'#b4b9fe')
        text(l+295,t+185,value,105,'#8df9c6' if i in (7,8) else '#ffc663')
        commands.extend(['ANIM_begin',f'ANIM_hide -1 {i-.5} {key}',f'ANIM_hide {i+.5} 20 {key}'])
        quad(.103,-.0724,.0082,.042,.021,area)
        commands.append('ANIM_end')
    # Compact navigation repeater with a heading rose and groundspeed.
    draw.rectangle((3000,1200,3960,1940),'#102134')
    # A circular rose in panel metres, accounting for the LCD aspect ratio.
    cx=-.179 if res else -.106
    sx,sy=960/.044,740/.030
    ox,oy=3480-.0097*sx,1570+.0018*sy
    for i in range(72):
        t=radians(i*5)
        pts=[(ox+sin(t)*d*sx,oy-cos(t)*d*sy) for d in (.0117,.0096 if i%6==0 else .0109)]
        draw.line(pts,'#a1e1eb' if i%6==0 else '#60879c',width=10 if i%6==0 else 5)
    text(ox,1270,'MAG',55,'#97dae8')
    text(3755,1320,'GS',66,'#8af8da')
    text(3755,1775,'km/h',54,'#9ce3eb')
    quad(cx,-.055,.0078,.044,.030,(3000,1200,3960,1940))
    number(cx+.013,-.0535,[7,8,9],.009)
    number(cx-.0097,-.0568,[10,11,12],.008)
    pointer(cx-.0097,-.0568,'sim/flightmodel/position/mag_psi',
            [(0,0),(360,-360)],.01215,.0083,.00185,True)
    commands.append('ANIM_end')

instruments(True)
export('JS3_RES_cockpit.obj')
verts.clear()
indices.clear()
commands.clear()
instruments()
commands.extend(['ANIM_begin','ANIM_hide 0 0 sim/cockpit2/switches/avionics_power_on'])
text(3450,2290,'IAS   km/h',82,'#85f2e4')
quad(-.179,-.055,.0078,.044,.030,(3000,2200,3900,2814))
number(-.179,-.059,[4,5,6],.018)
commands.append('ANIM_end')
export('JS3_cockpit.obj')
atlas.save(root/'RES_DCU.png')
atlas.point(lambda i:i*.84).save(root/'RES_DCU_LIT.png')
