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
font=ImageFont.truetype('C:/Windows/Fonts/consolab.ttf',44)
def label(i,text,color):
    x,y=(i%6)*340,(i//6)*80
    draw.text((x+169,y+40),text,fill=color,font=font,anchor='mm')
    return (x+2,y+2,x+336,y+77)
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
        crop=label(start+i,text,color)
        l,t,r,b=crop
        if field=='battery_percent':
            draw.rectangle(crop,'#06110c')
            for k in range(2):
                left=l+k*167
                draw.rounded_rectangle((left,t+3,left+162,b-3),7,'#173020',outline='#dce7da',width=3)
                if i:draw.rectangle((left+4,t+7,left+4+int(154*i/20),b-7),'#458a19' if i>4 else '#ac4717')
                draw.text((left+81,t+39),f'{5*i}%',font=font,anchor='mm',fill='white',stroke_width=2,stroke_fill='#12210b')
        if field in ('rpm','kw'):
            draw.rectangle(crop,'#0a100f',outline='#b1bfb9',width=2)
            if i:draw.rectangle((l+3,t+3,l+3+min(326,round(326*i/(40 if field=='kw' else 50))),b-3),'#346f1a')
            draw.text((l+167,t+37),text,font=font,anchor='mm',fill='white',stroke_width=2,stroke_fill='#121c18')
        if field=='status':
            draw.rectangle(crop,'#080e10')
            draw.line([(l+10,b-9),(l+68,b-9)],'#becbd4',5)
            raised=i in (3,4,5,6)
            tip=(l+29,t+16) if raised else (l+67,b-14)
            draw.line([(l+29,b-10),tip],'#d8e0e5',6)
            if raised:draw.line([(l+10,t+28),(l+48,t+5)],'#c4fcff',4)
            draw.text((l+201,t+39),text,font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',35),anchor='mm',
                      fill='#aff577' if i in (2,4,5) else color)
        quad(-.106,-.0415-n*.009,.00785,.047,.009,crop)
        commands.append('ANIM_end')

commands.extend(['ANIM_begin','ANIM_hide -1 0.5 '+ref+'status'])
row(0,'status',['OFF','SELF TEST','STANDBY','EXTENDING','READY','MOTOR','RETRACTING','SET IDLE'],0,1,'#ffcc57')
row(1,'battery_percent',[f'HV   {x:3d} %' for x in range(0,101,5)],8,5,'#67f3bf')
row(2,'rpm',[f'RPM   {x*100:4d}' for x in range(51)],29,100,'#e9f5ff')
row(3,'kw',[f'MOT  {x:2d} kW' for x in range(51)],80,1,'#8dd6fc')
commands.extend(['ANIM_end','ATTR_draw_disable'])
for x,y,w,h,name,tip in [
    (-.160,-.009,.022,.031,ref+'master','RES master power'),
    (-.106,-.030,.043,.018,ref+'pylon','RES mast - extend or retract at idle'),
    (-.123,-.081,.015,.014,ref+'source','Select DIAL at idle - press again with throttle idle for AXIS')]:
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

badge(0,'EXT',-.121,-.0295,.007,.014,.0063,'#a6edce')
badge(1,'RET',-.091,-.0295,.007,.014,.0063)
# Source key, physically separate from the rotating rim, works even with a
# USB throttle parked at full. The percentage is the request, RPM is measured.
for i,title in enumerate(['AXIS','DIAL']):
    commands.extend(['ANIM_begin',f'ANIM_hide {1-i} {1-i} '+ref+'dial_mode'])
    badge(2+i,title,-.123,-.081,.0083,.0145,.0064,'#ffc663' if not i else '#80faca')
    commands.append('ANIM_end')
for i in range(21):
    commands.extend(['ANIM_begin',f'ANIM_hide -1 {(i-.5)/20-.000001} '+ref+'power_setting',
                     f'ANIM_hide {(i+.5)/20} 2 '+ref+'power_setting'])
    badge(i+4,f'{i*5}%',-.089,-.081,.0075,.015,.0064,'#b0efff')
    commands.append('ANIM_end')

def export(name):
    commands.append('ATTR_draw_disable')
    for x,y,w,h,name_,tip in [
        (-.030,-.084,.058,.014,'soaringlab/panel/page','Flight or systems page'),
        (.030,-.084,.058,.014,'soaringlab/panel/xcsoar','Open XCSoar'),
        (0,-.055,.108,.025,'soaringlab/panel/drain','Systems page only: toggle wing water'),
        (-.107,.068,.017,.019,'sim/electrical/battery_1_toggle','Instrument battery'),
        (-.181,.005,.016,.014,'sim/systems/avionics_toggle','Avionics'),
        (0,.100,.058,.014,'soaringlab/glide/prepare','Prepare neutral glide'),
        (.085,.069,.016,.023,'sim/systems/total_energy_audio_toggle','Vario audio on / off'),
        (.099,-.072,.050,.022,'soaringlab/lift/toggle','Practice lift - click in a glide to activate or return to markers'),
        (.104,.067,.018,.016,'sim/flight_controls/canopy_toggle','Canopy'),
        (.124,.067,.016,.016,'sim/flight_controls/glider_all_release','Release launch cable')]:
        commands.append('ATTR_manip_command hand '+name_+' '+tip)
        quad(x,y,.026,w,h,(0,0,1,1))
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
for row_id,(bg,fg) in enumerate([('#214894','white'),('#171a3c','white'),
                                 ('#102134','white'),('#bbe4f5','#122849'),('#071521','white')]):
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
            quad(xx,y,.00812,w,h,(100*n+10,top+2,100*n+90,top+122))
            commands.append('ANIM_end')

def lcd(cx,cy,diam,tx,ty,radius):
    start=len(indices)
    a=radians(18)
    for j in range(65):
        t=2*3.14159265*(j-1)/64
        u,v=(cos(t),sin(t)) if j else (0,0)
        yy=cy+v*diam/2
        pos=(cx+u*diam/2,.185+cos(a)*yy-sin(a)*.0012,1.009-sin(a)*yy-cos(a)*.0012)
        verts.append('VT '+' '.join(f'{q:.8f}' for q in (*pos,0,sin(a),cos(a),(tx+u*radius)/4096,1-(ty-v*radius)/4096)))
    k=len(verts)+4-65
    for j in range(64):
        indices.extend((k,k+(j+1)%64+1,k+j+1))
    commands.append(f'TRIS {start+6} 192')

def instruments(res=False):
    commands.extend(['ANIM_begin','ANIM_hide 0 0 sim/cockpit2/switches/avionics_power_on'])
    # Circular blue total-energy indicator. Inner numbers are live.
    x,y,r=2570,540,495
    draw.ellipse((x-r,y-r,x+r,y+r),'#e1edff',outline='#193557',width=12)
    draw.ellipse((x-359,y-359,x+359,y+359),'#214894')
    for i in range(-25,26):
        t=radians(5.25*i)
        co,si=cos(t),sin(t)
        draw.line([(x-co*477,y-si*477),(x-co*(437 if i%5==0 else 460),y-si*(437 if i%5==0 else 460))],'#152445',width=6)
        if i%5==0:text(x-co*403,y-si*403,str(abs(i//5)),55,'#162e55')
    text(x,y-233,'TE   m/s',56,'#c8f3ff')
    text(x,y+33,'ALT   m',53,'#b4f1ff')
    draw.ellipse((x+25,y-91,x+45,y-71),'white')
    lcd(.101,.024,.0556,x,y,r)
    number(.0953,.0309,[13,14],.0106)
    number(.1092,.0309,[15],.0106)
    number(.101,.0156,[0,1,2,3],.0104)
    # A small scale marker sweeps along the left and top rim.
    for n in range(-10,11):
        t=radians(n*13.125)
        commands.extend(['ANIM_begin',f'ANIM_hide -99999 {(n-.5)*.5/.00508} sim/cockpit2/gauges/indicators/total_energy_fpm' if n>-10 else 'ANIM_hide -99999 -99000 sim/cockpit2/gauges/indicators/total_energy_fpm',
                         f'ANIM_hide {(n+.5)*.5/.00508} 99999 sim/cockpit2/gauges/indicators/total_energy_fpm' if n<10 else 'ANIM_hide 99000 99999 sim/cockpit2/gauges/indicators/total_energy_fpm'])
        quad(.101-.025*cos(t),.024+.025*sin(t),.0081,.003,.003,(3900,101,3990,180))
        commands.append('ANIM_end')
    # Tall violet supplementary speed, heading and local clock display.
    draw.rectangle((2090,1170,2840,2140),'#171a3c')
    draw.arc((2140,1230,3350,2090),132,228,'#aca3fe',width=83)
    for n in range(27):
        t=radians(-51+n*102/26)
        draw.line([(2745-cos(t)*600,1660+sin(t)*425),(2745-cos(t)*(555 if n%5==0 else 575),1660+sin(t)*(390 if n%5==0 else 412))],'#51498a',width=6)
    for yy,label_ in [(1266,'IAS   km/h'),(1540,'MAG   deg'),(1823,'LOCAL')]:
        text(2548,yy,label_,58,'#b4b9fe')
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
        draw.rectangle(area,'#171a3c')
        text(l+295,t+64,title,78,'#b4b9fe')
        text(l+295,t+185,value,105,'#8df9c6' if i in (7,8) else '#ffc663')
        commands.extend(['ANIM_begin',f'ANIM_hide -1 {i-.5} {key}',f'ANIM_hide {i+.5} 20 {key}'])
        quad(.103,-.0724,.0082,.042,.021,area)
        commands.append('ANIM_end')
    # Compact navigation repeater with a heading rose and groundspeed.
    draw.rectangle((3000,1200,3960,1940),'#102134')
    draw.ellipse((3020,1330,3550,1860),'#bbe4f5',outline='#78bad5',width=16)
    for i in range(36):
        t=radians(i*10)
        draw.line([(3285+sin(t)*245,1595-cos(t)*245),(3285+sin(t)*220,1595-cos(t)*220)],'#243f61',width=6)
    text(3285,1260,'HEADING',49,'#c6edf8')
    text(3740,1320,'GS',66,'#8af8da')
    text(3740,1775,'km/h',54,'#9ce3eb')
    draw.rectangle((3900,101,3990,180),'#ff6026')
    cx=-.179 if res else -.106
    quad(cx,-.055,.0078,.044 if res else .048,.030 if res else .037,(3000,1200,3960,1940))
    number(cx+.013,-.0535,[7,8,9],.010)
    number(cx-.0097,-.0568,[10,11,12],.0085)
    for n in range(36):
        t=radians(10*n)
        key='sim/flightmodel/position/mag_psi'
        commands.extend(['ANIM_begin',f'ANIM_hide -5 {10*n} {key}',f'ANIM_hide {10*n+10} 365 {key}'])
        quad(cx-.00975+.0109*sin(t),-.05675+(.009 if res else .0109)*cos(t),.0081,.0026,.0026,(3900,101,3990,180))
        commands.append('ANIM_end')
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
