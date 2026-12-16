"""Build the original Rapture prototype's OBJ8 interior from a dimensioned mesh."""
from contextlib import contextmanager
from pathlib import Path
from math import pi, sin, cos, radians, hypot
import numpy as np
from PIL import Image
from materials import OUT, SIZE, HEIGHT, TILES, make_materials

X,Y,Z = np.eye(3)
ZERO = np.zeros(3)


def unit(v):
    return v / np.linalg.norm(v)


def rot(axis, degrees):
    x,y,z = unit(axis)
    a = radians(degrees)
    skew = np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
    return np.eye(3)+skew*sin(a)+(skew@skew)*(1-cos(a))


def fmt(values):
    return " ".join(f"{v:.7f}".rstrip("0").rstrip(".") for v in values)


class Mesh:
    """Transforms are baked into vertices, OBJ8 changes happen around world pivots."""
    def __init__(self):
        self.vt, self.idx, self.commands = {}, [], []
        self.first = 0
        self.origin, self.basis = ZERO, np.eye(3)

    @contextmanager
    def local(self, origin, basis=np.eye(3)):
        save = self.origin, self.basis
        self.origin = self.origin + self.basis @ origin
        self.basis = self.basis @ basis
        yield
        self.origin, self.basis = save

    def flush(self):
        if self.first < len(self.idx):
            self.commands.append(f"TRIS {self.first} {len(self.idx)-self.first}")
            self.first = len(self.idx)

    @contextmanager
    def animate(self, pivot, *animations):
        self.flush()
        self.commands.append("ANIM_begin")
        p = self.origin+self.basis@pivot
        if np.linalg.norm(p)>0:
            self.commands.append(f"ANIM_trans {fmt(p)} {fmt(p)} 0 0 none")
        for axis, start, stop, lo, hi, ref in animations:
            if axis is None:
                a,b = self.basis@start,self.basis@stop
                self.commands.append(f"ANIM_trans {fmt(a)} {fmt(b)} {lo} {hi} {ref}")
            elif isinstance(start,list):
                self.commands.append(f"ANIM_rotate_begin {fmt(self.basis@axis)} {ref}")
                self.commands += ["ANIM_rotate_key "+fmt(pair) for pair in start]
                self.commands.append("ANIM_rotate_end")
                if stop is not None:
                    self.commands.append(f"ANIM_keyframe_loop {stop}")
            else:
                self.commands.append(f"ANIM_rotate {fmt(self.basis@axis)} {fmt([start,stop,lo,hi])} {ref}")
        if np.linalg.norm(p)>0:
            self.commands.append(f"ANIM_trans {fmt(-p)} {fmt(-p)} 0 0 none")
        yield
        self.flush()
        self.commands.append("ANIM_end")

    def face(self, mat, points, normals=None, uv=None):
        # Supply per-corner normals, or a direction to select the front face.
        p = np.asarray(points)
        n = unit(np.cross(p[1]-p[0],p[2]-p[0]))
        if np.ndim(normals)==1:
            if n@normals < 0:
                n = -n
            normals=None
        if normals is None:
            normals=[n]*len(p)
        if uv is None:
            uv = [(0,0),(1,0),(1,1),(0,1)]
        x,y,w,h = TILES[mat]
        ids = []
        for pos,vec,(s,t) in zip(p,normals,uv):
            row = (*tuple(self.origin + self.basis @ pos), *tuple(self.basis @ vec),
                   (x+3+s*(w-6))/SIZE, 1-(y+3+(1-t)*(h-6))/HEIGHT)
            assert np.all(np.isfinite(row)), (mat, p)
            ids.append(self.vt.setdefault(fmt(row),len(self.vt)))
        # OBJ8 requires clockwise front faces, opposite the right-hand normal.
        for i in range(1,len(ids)-1):
            cross = np.cross(p[i]-p[0],p[i+1]-p[0])
            assert np.linalg.norm(cross)>1e-12
            if cross@normals[0]>0:
                self.idx.extend((ids[0],ids[i+1],ids[i]))
            else:
                self.idx.extend((ids[0],ids[i],ids[i+1]))

    def write(self):
        self.flush()
        assert len(self.vt)<65536, len(self.vt)
        lines = ["I","800","OBJ","","TEXTURE cockpit.png","TEXTURE_LIT cockpit_LIT.png",
                 "TEXTURE_NORMAL cockpit_NML.png","NORMAL_METALNESS","GLOBAL_specular 1.0",
                 f"POINT_COUNTS {len(self.vt)} 0 0 {len(self.idx)}",""]
        lines += ["VT "+v for v in self.vt]
        end = len(self.idx)//10*10
        lines += ["IDX10 "+" ".join(map(str,self.idx[i:i+10])) for i in range(0,end,10)]
        lines += ["IDX "+str(i) for i in self.idx[end:]]
        lines += ["","ATTR_LOD 0 150",*self.commands,""]
        (OUT/"cockpit.obj").write_text("\n".join(lines), encoding="ascii", newline="\n")
        print(f"cockpit.obj, {len(self.vt)} vertices, {len(self.idx)//3} triangles")


m = Mesh()
GAUGES = "sim/cockpit2/gauges/indicators/"
CONTROLS = "sim/cockpit2/controls/"
CANOPY = "sim/flightmodel2/misc/canopy_open_ratio"


def circle(n):
    return np.arange(n)*2*pi/n


def box(mat,center,dimensions):
    half = np.array(dimensions)/2
    for a,b,c in [(X,Y,Z),(Y,Z,X),(Z,X,Y)]:
        for sign in (-1,1):
            o = center + c*sign*half
            u,v = a*half,b*half
            m.face(mat,[o-u-v,o+u-v,o+u+v,o-u+v],c*sign)


def ring(mat,z0,r0,z1,r1,n=36):
    """A cylindrical, annular or tapered strip, normal toward radius and/or +Z."""
    a = circle(n)
    vec = np.column_stack((np.cos(a),np.sin(a),np.zeros(n)))
    normals = (vec*(z1-z0)+Z*(r0-r1))/hypot(z1-z0,r1-r0)
    for i in range(n):
        j=(i+1)%n
        m.face(mat, [r0*vec[i]+z0*Z,r0*vec[j]+z0*Z,r1*vec[j]+z1*Z,r1*vec[i]+z1*Z],
               [normals[i],normals[j],normals[j],normals[i]],
               [(i/n,0),((i+1)/n,0),((i+1)/n,1),(i/n,1)])


def disc(mat,z,r,n=36,sign=1):
    a = circle(n)
    vec = np.column_stack((np.cos(a),np.sin(a),np.zeros(n)))
    for i in range(n):
        j=(i+1)%n
        m.face(mat,[Z*z,Z*z+r*vec[i],Z*z+r*vec[j]],Z*sign,
               [(.5,.5),.5+vec[i,:2]/2,.5+vec[j,:2]/2])


def rod(mat, start, end, radius, n=12, caps=True):
    z=unit(np.subtract(end,start))
    x=unit(np.cross(Y if abs(z[1])<.95 else X,z))
    with m.local(start,np.column_stack((x,np.cross(z,x),z))):
        length=np.linalg.norm(np.subtract(end,start))
        ring(mat,0,radius,length,radius,n)
        if caps:
            disc(mat,0,radius,n,-1)
            disc(mat,length,radius,n)


def pillow(mat,center,half,power=.6,n=20,k=8):
    """Soft superellipsoid, using analytic normals and a continuous stitched UV."""
    u,v=np.meshgrid(np.linspace(0,2*pi,n+1),np.linspace(-1.569,1.569,k+1))
    coords=np.stack((np.cos(v)*np.cos(u),np.cos(v)*np.sin(u),np.sin(v)),axis=-1)
    pts=center+np.sign(coords)*abs(coords)**power*half
    norm=np.sign(coords)*abs(coords)**(2-power)/half
    norm/=np.linalg.norm(norm,axis=-1,keepdims=True)
    for i in range(n):
        for j,sign in [(0,-1),(k,1)]:
            m.face(mat,[center+Z*half*sign,pts[j,i],pts[j,i+1]],Z*sign)
        for j in range(k):
            ij=[(j,i),(j,i+1),(j+1,i+1),(j+1,i)]
            m.face(mat,[pts[p] for p in ij],[norm[p] for p in ij],[(b/n,a/k) for a,b in ij])


def plaque(mat,center,u,v):
    o=np.array(center)
    m.face(mat,[o-u-v,o+u-v,o+u+v,o-u+v])


def stitches(origin,axis,across,normal,half,power,offset,length,spacing=.0052):
    """Follow a superellipsoid seam with a narrow welt and individual saddle stitches."""
    a,b,c=half
    exponent=2/power
    def surface(t,d):
        height=max(0,1-abs(t/a)**exponent-abs(d/b)**exponent)**(1/exponent)
        return np.asarray(origin)+axis*t+across*d+normal*(c*height)
    def strip(start,end,w,h,mat):
        p=surface(start,offset)+h*normal
        q=surface(end,offset)+h*normal
        m.face(mat,[p-w*across,q-w*across,q+w*across,p+w*across],normal)
    count=round(2*length/spacing)
    ts=np.linspace(-length,length,count+1)
    for p,q in zip(ts,ts[1:]):
        strip(p,q,.00086,.00008,"ink")
        strip(p+.00035,q-.00055,.00041,.00023,"thread")
        strip(p+.00030,p+.00103,.00049,.00026,"seam")


def screw(x,y,z,r=.0028):
    with m.local((x,y,z),rot(Z,x*1200+y*660)):
        ring("black",0,1.07*r,.00019,.98*r,16)
        ring("rim",.00019,.98*r,.00062,.82*r,16)
        disc("fastener",.00062,.82*r,16)


def dial(name,x,y,r):
    """Machined rings, PBR coatings and animated hands centered on panel local Z."""
    with m.local((x,y,0)):
        ring("black",0,r,.004,r,48)
        ring("bezel",.004,r,.006,.956*r,48)
        ring("steel",.006,.956*r,.006,.939*r,48)
        ring("black",.006,.939*r,.006,.88*r,48)
        ring("alloy",.006,.88*r,.0057,.866*r,48)
        ring("bezel",.0057,.866*r,.002,.84*r,48)
        if name=="hdg":
            with m.animate(ZERO,(Z,0,360,0,360,GAUGES+"compass_heading_deg_mag")):
                disc(name,.002,.841*r,48)
            m.face("orange",[(-.002,r,.0062),(.002,r,.0062),(0,.72*r,.0062)],Z)
            return
        disc(name,.002,.841*r,48)
        if name in ("alt","ias","te"):
            for side in (-1,1):
                for top in (-1,1):
                    screw(side*r*.81,top*r*.81,0)
        if name=="ias":
            hand(r,40,ZERO,"white",GAUGES+"airspeed_kts_pilot",
                 [(-100,150),(0,150),(150/1.852,0),(300/1.852,-150),(400,-150)])
        elif name=="te":
            hand(r,39,ZERO,"gold",GAUGES+"total_energy_fpm",
                 [(-4000,240),(-5/.00508,240),(0,90),(5/.00508,-60),(4000,-60)])
        elif name=="alt":
            # Altitude is feet. Short vermilion hand makes one turn per 10 km.
            for scale,factor,color,dz in [(10000,.69,"orange",-.0007),(1000,1,"white",0)]:
                keys=[(m/.3048,-360*m/scale) for m in range(-2000,20001,scale//4)]
                hand(factor*r,-360*1530/scale,Z*dz,color,GAUGES+"altitude_ft_pilot",keys)
        else:
            hand(r,-36.4,ZERO,"white","sim/cockpit2/gauges/actuators/barometer_setting_in_hg_pilot",
                 [(h/33.8638867,(1000-h)*2.8) for h in (950,1000,1050)])
        ring("black",.003,r*.103,.005,r*.085,16)
        disc("alloy",.005,r*.085,16)
        disc("ink",.0051,r*.055,16)


def hand(r,pose,offset,color,ref,keys):
    # A representative attitude baked into the mesh also makes unanimated previews legible.
    anim=[(v,a-pose) for v,a in keys]
    with m.animate(ZERO,(Z,anim,None,None,None,ref)), m.local(offset+.0039*Z,rot(Z,pose)):
        w=.028*r
        m.face(color,[(-w,-.18*r,0),(w,-.18*r,0),(.6*w,.60*r,0),
                      (0,.743*r,0),(-.6*w,.60*r,0)],Z,[(0,0),(1,0),(.8,.8),(.5,1),(.2,.8)])
        m.face("steel",[(-w,-.26*r,0),(w,-.26*r,0),(w,-.18*r,0),(-w,-.18*r,0)],Z)


DISPLAY_CENTER = np.array((0,.185,1.009))
DISPLAY_BASIS = rot(X,-18)
DISPLAY_SIZE = .120,.180
DISPLAY_DEPTH = .009
PANEL_CENTER = DISPLAY_CENTER - DISPLAY_BASIS@Z*DISPLAY_DEPTH


def export_screen():
    """Keep the 3-D panel dynamic texture on an isolated two-triangle surface."""
    base=OUT.parent
    panels=base/"cockpit_3d"/"-PANELS-"
    panels.mkdir(parents=True,exist_ok=True)
    standby = Image.new("RGB",(1024,1024),"#090e15")
    for target in (panels/"Panel.png",panels/"Panel_General.png",base/"JS3_cockpit_texture.png"):
        if not target.exists():
            standby.save(target)
    lines = ["I","800","OBJ","","TEXTURE JS3_cockpit_texture.png","GLOBAL_cockpit_lit",
             "GLOBAL_no_shadow","POINT_COUNTS 4 0 0 6",""]
    normal = DISPLAY_BASIS@Z
    for u,v in ((0,0),(1,0),(1,1),(0,1)):
        pos = DISPLAY_CENTER + DISPLAY_BASIS@((u-.5)*DISPLAY_SIZE[0]*X+(v-.5)*DISPLAY_SIZE[1]*Y)
        lines.append("VT "+fmt([*pos,*normal,u,v]))
    lines.extend([f"IDX {i}" for i in (0,2,1,0,3,2)])
    lines += ["","ANIM_begin","ANIM_trans 0 0.08 0.48 0 0.08 0.48 0 0 none",
              f"ANIM_rotate 1 0 0 0 -58 0 1 {CANOPY}",
              "ANIM_trans 0 -0.08 -0.48 0 -0.08 -0.48 0 0 none",
              "ATTR_cockpit","TRIS 0 6","ATTR_no_cockpit","ANIM_end",""]
    # display.py adds variant-specific screens and manipulators to this base.
    Path(__file__).with_name("surface.obj").write_text("\n".join(lines), encoding="ascii", newline="\n")


def glass():
    """Convex 0.35 mm crown covers with shallow outer chamfers and coating wear."""
    size=512
    y,x=np.mgrid[-1:1:512j,-1:1:512j]
    radius=np.hypot(x,y)
    edge=np.exp(-((radius-1)/.041)**2)
    noise=np.random.default_rng(184)
    haze=noise.normal(0,.42,x.shape)
    dust=(noise.random(x.shape)<.00072)*noise.uniform(4,31,x.shape)
    # The blue channel is nonmetallic, preserving the dielectric Fresnel response.
    tint=np.empty((size,size,4),np.uint8)
    tint[:]=(72,113,132,0)
    tint[...,3]=np.clip(5+edge*13+dust+haze,1,48)
    coating=np.empty_like(tint)
    coating[:]=(128,128,0,228)
    coating[...,3]=np.clip(234+haze-edge*16-dust,128,250)
    Image.fromarray(tint).save(OUT/"cockpit_glass.png")
    Image.fromarray(coating).save(OUT/"cockpit_glass_NML.png")
    data,idx=[],[]
    n=48
    for cx,cy,r,dz in [(-.106,.022,.034,0),(.101,.024,.033,.003),
                       (.179,-.056,.033,0),(-.053,-.119,.012,0)]:
        offset=len(data)
        for k,t in enumerate([0,.25,.50,.75,.96,1]):
            bevel = .12 if t==1 else 0
            rad=.858*r
            z=.00555+dz+.00035*(1-t*t)-(.00010 if bevel else 0)
            for a in (circle(n) if k else [0]):
                v=np.array([cos(a),sin(a),0])
                p=np.array([cx,cy,z])+t*rad*v
                normal=unit(Z+v*(.0007*t/rad+bevel))
                data.append(fmt([*(PANEL_CENTER+DISPLAY_BASIS@p),*(DISPLAY_BASIS@normal),
                                 *(.5+.494*t*v[:2])]))
            if k:
                for i in range(n):
                    a=offset+1+n*(k-1)+i
                    b=offset+1+n*(k-1)+(i+1)%n
                    idx.extend([offset,b,a] if k==1 else [a-n,b,a,a-n,b-n,b])
    for cx,cy,w,h,z in [(-.179,-.055,.046,.032,.00835),(-.106,-.055,.048,.037,.00835),
                         (.099,-.052,.051,.066,.00835),(0,0,.120,.180,.00945)]:
        offset=len(data)
        for su,sv in [(-1,-1),(1,-1),(1,1),(-1,1)]:
            pos=(cx+su*w/2,cy+sv*h/2,z)
            data.append(fmt([*(PANEL_CENTER+DISPLAY_BASIS@pos),*(DISPLAY_BASIS@Z),.5+.33*su,.5+.33*sv]))
        idx.extend(offset+i for i in (0,2,1,0,3,2))
    lines=["I","800","OBJ","","TEXTURE cockpit_glass.png","TEXTURE_NORMAL cockpit_glass_NML.png",
           "NORMAL_METALNESS","GLOBAL_specular 1.0","BLEND_GLASS","GLOBAL_no_shadow",
           f"POINT_COUNTS {len(data)} 0 0 {len(idx)}",""]
    lines.extend("VT "+row for row in data)
    limit=(len(idx)//10)*10
    lines.extend("IDX10 "+" ".join(map(str,idx[i:i+10])) for i in range(0,limit,10))
    lines.extend(f"IDX {i}" for i in idx[limit:])
    lines+=["","ATTR_LOD 0 25","ANIM_begin","ANIM_trans 0 0.08 0.48 0 0.08 0.48 0 0 none",
            f"ANIM_rotate 1 0 0 0 -58 0 1 {CANOPY}",
            "ANIM_trans 0 -0.08 -0.48 0 -0.08 -0.48 0 0 none",f"TRIS 0 {len(idx)}","ANIM_end",""]
    (OUT/"cockpit_glass.obj").write_text("\n".join(lines),encoding="ascii",newline="\n")


def rotary(x,y,r):
    with m.local((x,y,.001)):
        ring("steel",0,r*1.12,.0012,r*1.07,24)
        ring("black",.0012,r*1.07,.0018,r*.99,24)
        fluted(r,.0018,.016)
        ring("rim",.016,r*.95,.0175,r*.90,32)
        ring("satin",.0175,r*.90,.0177,r*.865,32)
        ring("anodized",.0177,r*.865,.018,r*.78,32)
        disc("phenolic",.018,r*.78,32)
        plaque("white",(0,.56*r,.0182),.0007*X,.31*r*Y)


def fluted(r,z0,z1):
    # A continuous scalloped barrel with a narrow land between cuts.
    n=80
    a=circle(n)
    rad=r*(.957+.043*np.cos(a*20))
    pts=np.column_stack((np.cos(a)*rad,np.sin(a)*rad,np.zeros(n)))
    normals=[unit(np.cross(pts[(i+1)%n]-pts[i-1],Z)) for i in range(n)]
    for i in range(n):
        j=(i+1)%n
        m.face("phenolic",[pts[i]+z0*Z,pts[j]+z0*Z,pts[j]+z1*Z,pts[i]+z1*Z],
               [normals[i],normals[j],normals[j],normals[i]],
               [(i/n,0),((i+1)/n,0),((i+1)/n,1),(i/n,1)])
        for z,sign in [(z0,-1),(z1,1)]:
            m.face("anodized",[pts[i]+z*Z,pts[j]+z*Z,z*Z],sign*Z,
                   [.5+.48*pts[k][:2]/r for k in (i,j)]+[(.5,.5)])


def rounded_profile(layers,steps=5):
    """Loft a rounded rectangle. Each row gives half sizes, radius and depth in mm.
    The final row's material is unused. Increasing and decreasing depths form
    the outside and inside walls of a recess respectively.
    """
    corners=[]
    for q,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        for theta in np.linspace(q*pi/2,(q+1)*pi/2,steps+1):
            corners.append((np.array([sx,sy,0.]),np.array([cos(theta),sin(theta),0.])))
    def section(row):
        w,h,r,z,_=row
        return [(sign*[w-r,h-r,0]+direction*r+z*Z)*.001 for sign,direction in corners]
    for a,b in zip(layers,layers[1:]):
        first,last=section(a),section(b)
        normals=[unit(n*(b[3]-a[3])+Z*((p-q)@n)*1000)
                 for p,q,(_,n) in zip(first,last,corners)]
        for j in range(len(corners)):
            i=j-1
            m.face(a[4],[first[i],first[j],last[j],last[i]],
                   [normals[i],normals[j],normals[j],normals[i]],
                   [(j/len(corners),0),((j+1)/len(corners),0),
                    ((j+1)/len(corners),1),(j/len(corners),1)])
    return section(layers[-1])


def flight_computer():
    # The portrait glass sits at 9.45 mm. Leave all 120 × 180 mm visible.
    rounded_profile([(69,108,10,0,"rubber"),(69,108,10,2.7,"rim"),
                     (68.3,107.3,9.3,3.4,"anodized"),(68.3,107.3,9.3,9.6,"steel"),
                     (67.9,106.9,8.9,10.05,"rim"),(67,106,8,10.6,"phenolic"),
                     (62,92,3,10.6,"anodized"),(60.4,90.4,1.2,9.55,"ink"),
                     (60.4,90.4,1.2,7.45,None)])
    plaque("ink",(0,0,.0074),X*.061,Y*.091)
    for side in (-1,1):
        for y in (-.099,.099):
            screw(.0705*side,y,0,.00255)
            rotary(.055*side,y,.0054)
        # Two narrow slots for the card door and side seal.
        box("ink",(.0646*side,0,.0107),(.0026,.032,.0004))
        box("rim",(.0646*side,0,.011),(.0016,.029,.00035))
    for name,x,y in [("pageKey",-.025,-.0988),("mapKey",.025,-.0988),("glideKey",0,.0988)]:
        with m.local((x,y,.01055)):
            pts=rounded_profile([(16.5,5,3.3,0,"ink"),(16.5,5,3.3,.31,"ink"),
                                 (15.6,4.1,2.4,.31,"rubber"),(15.45,3.95,2.25,1.76,"rim"),
                                 (14.9,3.4,1.7,2.31,None)],3)
            for i in range(len(pts)):
                tri=[.00231*Z,pts[i-1],pts[i]]
                m.face(name,tri,Z,[(.5+p[0]/.0298,.5+p[1]/.0068) for p in tri])
    for side in (-1,1):
        for i in range(4):
            box("ink",(side*(.029+i*.0028),.099,.01075),(.00125,.0046,.0004))


def toggle(x,y,ref=None,cap="sleeve",angle=None):
    with m.local((x,y,.001)):
        ring("rubber",-.0009,.0063,.0001,.0063,24)
        ring("nickel",.0001,.0063,.0004,.0058,24)
        for a in circle(6):
            with m.local(ZERO,rot(Z,a*180/pi)):
                for mat,z0,z1,r0,r1 in [('satin',.0004,.00245,.00572,.00572),
                                        ('sleeve',.00245,.0029,.00572,.00517)]:
                    f=cos(pi/6)
                    m.face(mat,[(f*r0,-.5*r0,z0),(f*r0,.5*r0,z0),
                                (f*r1,.5*r1,z1),(f*r1,-.5*r1,z1)],X+Z)
        # The flat of each nut faces +X. Match the cap to the corners at ±30°.
        with m.local(ZERO,rot(Z,30)):
            disc("satin",.0029,.00517,6)
        ring("rim",.00291,.0038,.00338,.0036,24)
        ring("sleeve",.00338,.0036,.00356,.00325,24)
        ring("black",.00356,.00325,.00306,.00292,24)
        disc("ink",.00307,.00293,20)
        def stalk():
            ring("sleeve",.002,.0019,.010,.0014,20)
            ring("rim",.0098,.0015,.0104,.0021,20)
            ring(cap,.0104,.0021,.0179,.00242,20)
            ring(cap,.0179,.00242,.01866,.00214,20)
            ring(cap,.01866,.00214,.019,.00153,20)
            disc(cap,.019,.00153,20)
        if ref:
            with m.animate(ZERO,(X,25,-25,0,1,ref)):
                stalk()
        else:
            with m.local(ZERO,rot(X,angle if angle is not None else 23 if x<0 else -23)):
                stalk()


def master_guard():
    """Stamped safety cover in mm. Fixed saddle, pivot pin and a moving folded hood."""
    with m.local((-.160,.005,.008)):
        box("anodized",(0,-.011,-.0076),(.021,.028,.00072))
        # Spring and bearing sit on the same X axis as the guard animation.
        rod("satin",(-.0117,0,0),(.0117,0,0),.00131,20)
        for side in (-1,1):
            with m.local((side*.0082,0,0),rot(Y,90*side)):
                box("rim",(.003*side,-.001,0),(.008,.006,.0016))
                ring("satin",.001,.00288,.0026,.00288,24)
                ring("sleeve",.0026,.00288,.00295,.0025,24)
                disc("fastener",.00295,.0025,24)
                disc("satin",.003,.00123,20)
        # Wound wire, not an opaque cylinder.
        steps=96
        last=None
        for i,t in enumerate(np.linspace(0,12*pi,steps+1)):
            p=np.array([-.0023+.0046*i/steps,.00193*cos(t),.00193*sin(t)])
            radial=Y*cos(t)+Z*sin(t)
            normals=[X*cos(a)+radial*sin(a) for a in circle(6)]
            row=[p+.000335*n for n in normals]
            if last:
                for j in range(6):
                    m.face("satin",[last[j-1],last[j],row[j],row[j-1]],
                           [prev[j-1],prev[j],normals[j],normals[j-1]],
                           [((j+5)/6,(i-1)/steps),((j+6)/6,(i-1)/steps),((j+6)/6,i/steps),((j+5)/6,i/steps)] if j==0 else
                           [((j-1)/6,(i-1)/steps),(j/6,(i-1)/steps),(j/6,i/steps),((j-1)/6,i/steps)])
            last,prev=row,normals
        rod("satin",(-.0023,.00193,0),(-.0023,.002,-.007),.00033,8)
        with m.animate(ZERO,(X,0,-102,0,1,"soaringlab/res/master_on")):
            for side in (-1,1):
                with m.local((side*.003,0,0),rot(Y,side*90)):
                    ring("lacquer",0,.00255,.004,.00255,24)
                    disc("lacquer",0,.00255,24,-1)
                    disc("inside",.004,.00255,24)
            # Swept U-section has a concave inner surface, rolled corners,
            # a deeper skirt near the tip and a slight outward lifting lip.
            sections=[(.8,6.9,2.05,-1),(-.4,7.3,3.5,-1.5),(-3,8.0,7.8,-2),
                      (-6,8.8,11.8,-2.8),(-8,9,13.2,-3.4),(-10,9,13.9,-3.8),
                      (-16,9,14.7,-4.1),(-21,8.8,15.1,-3.7),(-24,8.5,15.4,-1.4),
                      (-26,8.35,15.85,4),(-27.5,8.2,16.4,11),(-28.3,7.7,16.3,14.1)]
            rows=[]
            for y,w,h,b in sections:
                contour=[(-w,b),(-w,h-2.1),(-w+.26,h-1.06),(-w+1,h-.29),(-w+2.1,h),
                         (0,h+.22),(w-2.1,h),(w-1,h-.29),(w-.26,h-1.06),(w,h-2.1),
                         (w,b),(w-1.14,b),(w-1.14,h-2.1),(w-2,h-1.18),(0,h-.96),
                         (-w+2,h-1.18),(-w+1.14,h-2.1),(-w+1.14,b)]
                rows.append([np.array([x,y,z])*.001 for x,z in contour])
            def normal(i,j):
                along=rows[min(len(rows)-1,i+1)][j]-rows[max(0,i-1)][j]
                across=rows[i][(j+1)%18]-rows[i][j-1]
                return unit(np.cross(along,across))
            for i in range(len(rows)-1):
                for j in range(18):
                    k=(j+1)%18
                    corners=[(i,j),(i,k),(i+1,k),(i+1,j)]
                    # Give tall side walls their own projection. Equal spacing
                    # per edge stretches lacquer grain across the whole skirt.
                    def coat_uv(u,v):
                        x,y,z=rows[u][v]*1000
                        if j in (0,9,11,16):
                            return ((z+5)/23,(1-y)/30)
                        return ((x+10)/20,(1-y)/30)
                    if j in (0,9,11,16):
                        # Smooth along the skirt while retaining the folded edge.
                        normals=[unit(np.cross(rows[min(u+1,len(rows)-1)][v]-rows[max(u-1,0)][v],
                                               rows[u][k]-rows[u][j])) for u,v in corners]
                    elif 1<=j<9:
                        normals=[normal(u,v) for u,v in corners]
                    else:
                        normals=np.cross(rows[i+1][j]-rows[i][j],rows[i][k]-rows[i][j])
                    m.face("inside" if 11<=j<=16 else "lacquer",[rows[u][v] for u,v in corners],normals,
                           [coat_uv(u,v) if j not in (10,17) else (v/18,u/11) for u,v in corners])
            for row,axis in [(rows[0],Y),(rows[-1],-Y)]:
                for group in [(0,1,16,17),(1,2,3,15,16),(3,4,5,14,15),
                              (5,6,7,13,14),(7,8,9,12,13),(9,10,11,12)]:
                    m.face("lacquer",[row[j] for j in group],axis,
                           [(.5+row[j][0]*50,.25+row[j][2]*40) for j in group])
            for i in range(4):
                with m.local((0,-.0188-i*.00194,.0151+i*.00021)):
                    pillow("lacquer",ZERO,(.00668,.00043,.00058),.69,16,4)


def radio_digits(transponder, standby=False):
    """Recessed decimal drums, quantized per digit at integer dataref steps."""
    freq="com1_standby_frequency_hz_833" if standby else "com1_frequency_hz_833"
    ref="sim/cockpit2/radios/actuators/"+("transponder_code" if transponder else freq)
    count=4 if transponder else 6
    y=.008 if transponder else (.002 if standby else .010)
    m.flush()
    m.commands.extend(["ANIM_begin","ANIM_hide 0 0 sim/cockpit2/switches/avionics_power_on"])
    for place in range(count):
        unit=10**place
        x=((count-1)*.5-place)*.0056
        if not transponder:
            x+=.0009 if x>0 else -.0009
        keys=[]
        for d in range(10):
            keys.extend([(unit*d,d*36),(unit*(d+1)-.25,d*36)])
        keys.append((10*unit,360))
        with m.local((x,y,-.0061)),m.animate(ZERO,(X,keys,10*unit,None,None,ref)):
            for d in range(10):
                with m.local(ZERO,rot(X,-36*d)):
                    plaque("digit"+str(d),.010*Z,.00275*X,.00325*Y)
    if not transponder:
        plaque("ink",(0,y-.0025,.004),.00061*X,.00061*Y)
    m.flush()
    m.commands.append("ANIM_end")


def radio_stack():
    # Concave shoulders blend the main panel into the narrow radio pedestal.
    for side in (-1,1):
        a=np.array((.046*side,-.095,0))
        prev=np.array((.118*side,-.095,0))
        for v in np.linspace(0,pi/2,16)[1:]:
            p=np.array((side*(.118-.072*sin(v)),-.167+.072*cos(v),0))
            m.face("sill",[a,prev,p],Z)
            m.face("pad",[prev,p,p-.059*Z,prev-.059*Z],side*X-Y)
            prev=p
        screw(.039*side,-.107,.0003,.0035)
    box("pad",(0,-.195,-.031),(.092,.200,.0618))
    plaque("stem",(0,-.195,0),.046*X,.100*Y)
    for idx,y in enumerate([-.137,-.190]):
        with m.local((0,y,0)):
            pillow("black",(0,0,.001),(.036,.025,.002),.44,18,6)
            plaque("radio"+str(idx),(0,0,.0032),.033*X,.024*Y)
            plaque("lcd2",(0,.006,.0033),.0186*X,.0094*Y)
            m.flush()
            m.commands.extend(["ANIM_begin","ANIM_hide 0 0 sim/cockpit2/switches/avionics_power_on"])
            plaque("lcd"+str(idx),(0,.006,.0035),.0186*X,.0094*Y)
            m.flush()
            m.commands.append("ANIM_end")
            radio_digits(idx==1)
            if idx==0:
                radio_digits(False,True)
            for side in (-1,1):
                rotary(.020*side,-.015,.007)
                for top in (-1,1):
                    screw(.035*side,.022*top,0,.0029)
    for i in range(8):
        with m.local(((i%4-1.5)*.0187,-.232-.0336*(i//4),0)):
            ring("steel",0,.008,.003,.007,12)
            ring("black",.003,.007,.009,.006,12)
            disc("fuse"+str(i),.009,.006,12)
    with m.local((.053,-.114,0)):
        ring("metal",0,.005,.002,.004,12)
        disc("ink",.002,.0036,12)


def pushbutton(x,y,label):
    with m.local((x,y,.0072)):
        ring("bezel",0,.0054,.002,.0052,16)
        ring("steel",.002,.0052,.0024,.0047,16)
        disc(label,.0024,.0047,16)


def vario_case():
    """Tall right-hand instrument with stacked buttons by the glass edge."""
    with m.local((.106,-.052,0)):
        rounded_profile([(35,40,5,0,"rubber"),(35,40,5,2,"anodized"),
                         (34.8,39.8,4.8,5.4,"rim"),(34.1,39.1,4.1,6,"bezel"),
                         (32,37,2,6,"ink")])
        plaque("bezel",.006*Z,.032*X,.037*Y)
        with m.local((-.007,0,0)):
            rounded_profile([(27.7,35.2,2,6,"anodized"),(27,34.5,1.4,7.2,"rim"),
                             (26,33.5,.6,7.2,"black"),(25.9,33.4,.5,6.8,"ink")])
        plaque("lcd2",(-.007,0,.0068),.0258*X,.0334*Y)
        for side in [-1,1]:
            rotary(.028,.034*side,.0086)
            screw(-.032,.037*side,.0062,.0016)
        pushbutton(.028,.011,"ack")
        pushbutton(.028,-.011,"esc")
        for x in [.025,.031]:
            with m.local((x,0,.0064)):
                disc("steel",.0002,.0024,12)
                disc("thread",.0006,.0016,12)


@contextmanager
def powered_panel(res):
    # One common interior mesh. Only the RES root OBJ has motor manipulators.
    m.flush()
    m.commands.extend(["ANIM_begin", "ANIM_hide "+("0 0" if res else "1 99")+
                       " sim/aircraft/engine/acf_num_engines"])
    yield
    m.flush()
    m.commands.append("ANIM_end")


def res_controller():
    # Compact locking toggle above the LCD with a machined ferrule and amber tip.
    with m.local((0,.0275,.006)):
        box("black",ZERO,(.014,.013,.002))
        ring("steel",.001,.0064,.002,.0058,24)
        ring("nickel",.002,.0058,.003,.0052,6)
        disc("alloy",.003,.0052,6)
        disc("black",.0032,.0038,18)
        with m.animate(ZERO,(X,19,-19,0,1,"soaringlab/res/mast_switch")):
            ring("steel",.001,.0033,.005,.002,20)
            ring("nickel",.005,.002,.011,.0016,20)
            ring("steel",.010,.0026,.011,.0029,20)
            ring("orange",.011,.0029,.015,.0031,24)
            ring("gold",.015,.0031,.0157,.0026,24)
            disc("orange",.0157,.0026,24)
    # Knurled encoder with an enamel witness line and stationary index marks.
    with m.local((0,-.026,.006)):
        ring("steel",0,.0093,.001,.0088,40)
        disc("black",.001,.0088,40)
        for n in range(11):
            with m.local(ZERO,rot(Z,135-27*n)):
                box("white" if n<10 else "orange",(0,.00845,.0012),(.00055,.0013,.0004))
        with m.animate(ZERO,(Z,135,-135,0,1,"soaringlab/res/power_setting")):
            ring("nickel",.001,.0069,.0025,.0071,40)
            fluted(.0071,.0025,.014)
            ring("satin",.014,.0071,.015,.0064,40)
            disc("black",.015,.0064,40)
            disc("rubber",.0152,.0048,36)
            box("white",(0,.004,.0155),(.0012,.0045,.0005))
            disc("steel",.0156,.0012,18)
    with m.local((-.016,-.024,.006)):
        pillow("steel",ZERO,(.0068,.00365,.002),.34,16,8)


def auxiliary(x,y,kind):
    with m.local((x,y,0)):
        r=.034
        for side in (-1,1):
            for upper in (-1,1):
                screw(.028*side,.028*upper,0,.0034)
        ring("black",0,r,.005,r,48)
        ring("steel",.005,r,.006,r*.963,48)
        disc("bezel",.006,r*.963,48)
        if kind=="heading":
            with m.local((-.005,0,.006)):
                disc("ink",.001,.0288,48)
                ring("anodized",0,.0296,.0026,.0293,48)
                ring("steel",.0026,.0293,.00295,.0289,48)
                ring("rim",.00295,.0289,.00295,.02845,48)
                ring("ink",.00295,.02845,.00165,.0281,48)
            for y0 in (-.012,0,.012):
                # Keep the left edge of each button clear of the circular LCD.
                xx=.0271 if y0==0 else .0259
                pillow("black",(xx,y0,.007),(.0034,.005,.0016),.49,12,6)
        else:
            engine=kind=="engine"
            w,h=(.046,.032) if engine else (.048,.037)
            a,b=w*500,h*500
            with m.local((0,.001,0)):
                rounded_profile([(a+1.4,b+1.4,2,6,"anodized"),(a+.85,b+.85,1.45,7.5,"rim"),
                                 (a+.2,b+.2,.8,7.5,"ink"),(a,b,.6,6.8,"black")],3)
            plaque("lcd2",(0,.001,.0068),X*w/2,Y*h/2)
            if engine: rotary(0,-.024,.0065)
            if engine:
                toggle(-.012,.021,angle=-17)
                toggle(.012,.021,angle=-17)
                with m.local((.013,-.022,.006)):
                    disc("black",.0005,.004,16)
                    disc("green",.001,.0029,16)
            else:
                with powered_panel(True):
                    res_controller()
                with powered_panel(False):
                    rotary(0,-.0256,.0065)
                    for k in range(4):
                        with m.local(((k-1.5)*.009,.024,.0063)):
                            box("black",ZERO,(.006,.006,.001))
                            box("green",.0009*Z,(.0016,.0035,.001))


def visor(path):
    """Glare shield in section. A rounded leading edge projects towards the pilot."""
    arcs=[]
    for p in path:
        x,y,_=p
        t=abs(x)/.221
        lift=(1-t**2.2)**.84
        h=.005+.022*lift
        depth=.012+.026*lift
        out=np.array([.011*x/.221,h,0.])
        arcs.append([p-Z*.029+out*.17,p-Z*.010+out*.68,
                     p+Z*(depth-.004)+out,p+Z*(depth-.001)+out*.94,
                     p+Z*depth+out*.76,p+Z*(depth-.0008)+out*.56,
                     p+Z*(depth-.003)+out*.42,p+.001*Z-out*.023])
    mats=["pad","cowl","cowl","rubber","cowl","cowl","ink"]
    for i,(a,b) in enumerate(zip(arcs,arcs[1:])):
        for j,mat in enumerate(mats):
            # Use continuous UV coordinates across the arch to avoid visible stripes.
            s=i/(len(path)-1)
            u=(i+1)/(len(path)-1)
            m.face(mat,[a[j],b[j],b[j+1],a[j+1]],uv=[(s,0),(u,0),(u,1),(s,1)])
    for sign,points in [(1,arcs[0]),(-1,arcs[-1])]:
        for a,b in zip(points[1:-1],points[2:]):
            m.face("pad",[points[0],a,b],sign*X)


def panel():
    with m.animate(np.array((0,.08,.48)),(X,0,-58,0,1,CANOPY)), m.local(PANEL_CENTER,DISPLAY_BASIS):
        # A flat brow eases into a tapered shoulder and tighter lower side radius.
        half=[]
        for x in np.linspace(0,.221,51):
            u=x/.221
            y=.119-.006*u**2-.167*u**3.40
            half.append(np.array([x,y,0]))
        arch=list(reversed(half))+[p*np.array([-1,1,1]) for p in half[1:]]
        path=[np.array([.221,-.095,0]),*arch,np.array([-.221,-.095,0])]
        profile=[(-.211,.55,-.111),(-.14,.84,-.079),(-.057,.96,-.032),
                 (-.015,1.018,-.003),(-.006,1.016,0),(.001,1.012,0),(.002,1.006,0),(.0003,.997,0)]
        for i,p in enumerate(path):
            q=path[(i+1)%len(path)]
            for j in range(len(profile)-1):
                a,b,c=profile[j]
                d,e,f=profile[j+1]
                pts=[b*p+Z*a+Y*c,b*q+Z*a+Y*c,e*q+Z*d+Y*f,e*p+Z*d+Y*f]
                m.face(["cowl","cowl","pad","pad","pad","bezel","black"][j],pts)
            m.face("cowl", [Z*(-.211)-Y*.111,.55*p-.211*Z-.111*Y,.55*q-.211*Z-.111*Y],-Z)
            m.face("face",[ZERO,p,q],Z,[((2045+9100*v[0])/4090,(917+9100*v[1])/2042)
                                         for v in (ZERO,p,q)])
        visor(arch)
        dial("ias",-.106,.022,.034)
        dial("alt",.179,-.056,.033)
        dial("qnh",-.053,-.119,.012)
        auxiliary(.106,.024,"heading")
        auxiliary(-.106,-.056,"navigation")
        auxiliary(-.179,-.056,"engine")
        vario_case()
        toggle(-.107,.068,"sim/cockpit2/electrical/battery_on[0]")
        toggle(-.091,.068)
        toggle(.085,.069,"sim/cockpit2/switches/total_energy_audio_on")
        toggle(.101,.069)
        toggle(-.181,.005,"sim/cockpit2/switches/avionics_power_on")
        toggle(-.181,-.012,cap="blue")
        with powered_panel(True):
            toggle(-.160,-.009,"soaringlab/res/master_on")
            master_guard()
        with powered_panel(False):
            box("anodized",(-.158,-.002,.0007),(.028,.033,.0012))
            with m.local((-.158,-.002,.0013)):
                ring("rim",0,.008,.001,.007,32)
                disc("phenolic",.001,.007,32)
        rotary(.161,-.077,.005)
        flight_computer()
        radio_stack()


def cockpit_tub():
    # Inner U section below the canopy rail. Leave room beneath the fabric
    # for the full-throw control column and the glider's wheel housing.
    stations = [
        # z, sill width, sill height, floor height
        (.415,.166,.045,-.15),(.60,.198,.070,-.190),(.75,.225,.060,-.209),
        (.90,.244,.053,-.229),(1.00,.255,.055,-.243),(1.25,.279,.062,-.260),
        (1.45,.293,.073,-.266),(1.65,.296,.096,-.270),(1.80,.289,.118,-.268),
        (2.0,.269,.158,-.260),(2.12,.232,.230,-.250)]
    for j,(z0,w0,s0,b0) in enumerate(stations[:-1]):
        z1,w1,s1,b1=stations[j+1]
        for hand in (-1,1):
            def section(z,w,s,b):
                return [np.array(p) for p in [
                    (hand*w*1.045,s+.010,z),(hand*w,s+.010,z),(hand*w*.976,s,z),
                    (hand*w*.97,s*.2,z),(hand*w*.84,b*.50,z),
                    (hand*w*.56,b*.89,z),(hand*w*.39,b,z),(0,b,z)]]
            p=section(z0,w0,s0,b0)
            q=section(z1,w1,s1,b1)
            for i,mat in enumerate(["sill","sill","pad","leather","pad","pad","rubber"]):
                m.face(mat,[p[i],q[i],q[i+1],p[i+1]],Y if i<=1 or i>=5 else -hand*X)
            rod("thread",p[2],q[2],.0012,5,False)
            rod("steel",p[1],q[1],.0026,8,False)
            if j in (0,len(stations)-2):
                boundary=p if j==0 else q
                forward=Z if j==0 else -Z
                o=boundary[0].copy()
                o[0]=0
                for a,b in zip(boundary[1:],boundary[2:]):
                    m.face("pad",[o,a,b],forward)
    # Heel tracks and steel rudder pedals with independent movement.
    for side in (-1,1):
        # Pads along the cockpit sides have a stitched edge facing the pilot.
        with m.local((side*.279,.022,1.456),rot(X,-4)):
            pad=(.015,.032,.235)
            pillow("leather",ZERO,pad,.57,28,16)
            stitches(ZERO,Z,Y,-side*X,(.235,.032,.015),.57,.010,.193)
        with m.local((side*.077,-.209,.955),rot(X,7)):
            shoe=.115
            pillow("rubber",(0,-.008,0),(.058,.011,shoe+.016),.40,16)
            for k in range(6):
                z=.034*k-.09
                rod("steel",(-.045,.003,z),(.045,.003,z),.003,6)
        with m.local((side*.082,-.103,.625)):
            rod("steel",(0,-.072,-.12),(0,-.127,.256),.009)
            with m.animate(ZERO,(None,.046*side*Z,-.046*side*Z,-1,1,CONTROLS+"yoke_heading_ratio")):
                rod("alloy",(0,-.068,0),(0,.048,0),.011)
                pillow("rubber",(0,.016,.008),(.047,.048,.012),.42,16)
                for k in range(-2,4):
                    rod("metal",(-.04,k*.013,.020),(.04,k*.013,.020),.002,6)


def seat():
    # A low reclined shell, dual bolsters and a separate upholstered headrest.
    with m.local((0,-.177,1.442),rot(X,6)):
        pillow("navy",(0,-.022,0),(.176,.042,.200),.45,32,12)
        pillow("cloth",(0,.003,0),(.131,.024,.180),.43,26)
        for side in (-1,1):
            center=(.147*side,.003,0)
            pillow("leather",center,(.033,.039,.174),.63,28,18)
            stitches(center,Z,X,Y,(.174,.033,.039),.63,-.018*side,.146)
    with m.local((0,.052,1.799),rot(X,31)):
        pillow("pad",(0,0,.012),(.208,.283,.048),.45,32,12)
        pillow("leather",(0,0,-.018),(.184,.271,.045),.47,28)
        for row in range(-1,2):
            pillow("cloth",(0,.147*row,-.058),(.120,.072,.019),.36,26)
        for side in (-1,1):
            center=(.164*side,-.005,-.044)
            pillow("leather",center,(.046,.243,.049),.59,32,14)
            stitches(center,Y,X,-Z,(.243,.046,.049),.59,.008*side,.20,.0064)
            # Two articulated harness straps in front of the shoulder pads.
            with m.local((.089*side,.038,-.084),rot(Z,-9*side)):
                box("belt",ZERO,(.048,.447,.004))
                for edge in (-1,1):
                    rod("steel",(.021*edge,-.223,-.002),(.021*edge,.223,-.002),.00065,5,False)
                box("metal",(0,.072,-.004),(.056,.04,.006))
                box("belt",(0,.072,-.008),(.046,.026,.004))
                box("alloy",(0,.072,-.011),(.052,.008,.005))
                box("orange",(0,.045,-.004),(.043,.009,.003))
                # Guide the webbing over the backrest and into the lap buckle.
                with m.local((0,.225,0),rot(X,73)):
                    box("belt",(0,.051,0),(.048,.104,.005))
                with m.local((0,-.223,0),rot(X,-8)):
                    box("belt",(0,-.029,0),(.048,.062,.005))
                box("metal",(0,-.25,-.003),(.048,.013,.005))
    with m.local((0,.343,1.905),rot(X,17)):
        pillow("pad",(0,0,.018),(.107,.097,.044),.41,24)
        pillow("leather",(0,0,-.015),(.102,.090,.042),.57,32,16)
        for side in (-1,1):
            stitches((0,0,-.015),Y,X,-Z,(.09,.102,.042),.57,.076*side,.057)
        plaque("seat",(0,.022,-.057),-.071*X,.013*Y)
    with m.local((0,-.112,1.582),rot(X,43)):
        box("alloy",ZERO,(.147,.035,.017))
        for side in (-1,1):
            with m.local((.063*side,0,0),rot(Y,-side*20)):
                box("belt",(.053*side,0,0),(.112,.045,.006))
        rod("steel",(0,0,-.008),(0,0,-.015),.031,24)
        rod("red",(0,0,-.015),(0,0,-.021),.022,24)
        box("white",(0,0,-.021),(.022,.004,.001))


def stick():
    pivot = np.array((0,-.213,1.154))
    pillow("black",pivot+Y*.005,(.067,.037,.072),.71)
    with m.animate(pivot,(Z,14,-14,-1,1,CONTROLS+"yoke_roll_ratio"),
                         (X,-12,12,-1,1,CONTROLS+"yoke_pitch_ratio")), m.local(pivot):
        rod("steel",(0,0,0),(0,.168,.017),.013)
        for i in range(5):
            pillow("rubber",(0,.032+.010*i,.004),(.048-.004*i,.009,.048-.004*i),.67,14,6)
        with m.local((0,.173,.020),rot(X,8)):
            pillow("leather",ZERO,(.022,.057,.025),.73,30,16)
            for side in (-1,1):
                stitches(ZERO,Y,X,Z,(.057,.022,.025),.73,.013*side,.038,.0037)
            for i in range(3):
                pillow("rubber",(0,-.031+.018*i,-.017),(.018,.009,.011),.70,12,6)
            pillow("pad",(-.005,.048,0),(.034,.025,.026),.51)
            rod("black",(-.015,.050,.018),(-.015,.050,.028),.012)
            rod("blue",(-.015,.050,.028),(-.015,.050,.032),.009)
            rod("steel",(.011,.051,.018),(.011,.051,.027),.009)
            rod("red",(.011,.051,.027),(.011,.051,.030),.006)
            box("green",(0,.014,.025),(.019,.009,.004))
            for k in (-1,0,1):
                box("bezel",(.004*k,.014,.027),(.001,.008,.0006))


def handles():
    # Sliding airbrake, flaps and gear levers, with colored handgrips.
    for side in (-1,1):
        with m.local((side*.235,-.028,1.275)):
            pillow("pad",ZERO,(.040,.035,.272),.36,24)
            pillow("sill",(0,.024,0),(.034,.015,.266),.48,28,18)
            if side<0:
                levers = [
                    ("grip_blue","brk",-.151,.127,"speedbrake_ratio"),
                    ("grip_dark","fl",.099,.142,"flap_handle_request_ratio")]
            else:
                levers = [("rubber","gear",-.078,.185,"gear_handle_down")]
            for mat,name,offset,travel,ref in levers:
                with m.local((-.006*side,.040,offset)):
                    box("ink",ZERO,(.013,.002,travel+.032))
                    for edge in (-1,1):
                        box("steel",(edge*.0064,.0009,0),(.0008,.00075,travel+.031))
                    for end in (-1,1):
                        with m.local((0,.0014,end*(travel/2+.010)),rot(X,-90)):
                            screw(0,0,0,.0031)
                    if name=="fl":
                        for k in range(6):
                            box("steel",(.010,.0014,travel*(k/5-.5)),(.007,.001,.002))
                    plaque(name,(.019*side,.0015,0),Z*travel*.57,X*.007)
                    with m.animate(ZERO,(None,ZERO,Z*travel,0,1,CONTROLS+ref)), m.local(-Z*travel/2):
                        rod("metal",(0,-.002,0),(0,.046,0),.006)
                        rod("rubber",(0,.002,0),(0,.006,0),.008)
                        rod("steel",(0,.022,0),(0,.025,0),.007)
                        rod("nickel",(0,.025,0),(0,.031,0),.0076)
                        if name=="gear":
                            with m.local((-.006,.049,0),rot(Y,-90)):
                                for i in range(-2,3):
                                    ring("rubber",.005*i-.002,.023,.005*i+.002,.023,36)
                                    ring("black",.005*i+.002,.023,.005*i+.003,.023,36)
                                ring("rubber",.013,.023,.015,.021,36)
                                disc("grip_dark",.015,.021,36)
                                ring("alloy",.015,.012,.016,.010,28)
                                disc("metal",.016,.010,28)
                                screw(0,0,.016,.0046)
                                disc("rubber",-.012,.023,28,-1)
                        elif name=="fl":
                            # Forward-canted, padded leather paddle on a polished tube.
                            rod("nickel",(0,.027,0),(.012,.062,-.015),.006,20)
                            with m.local((.012,.066,-.015),rot(X,-21)):
                                pillow("grip_dark",ZERO,(.017,.031,.018),.49,36,22)
                                for side in (-1,1):
                                    stitches(ZERO,Y,X,Z,(.031,.017,.018),.49,.011*side,.026,.0032)
                                stitches(ZERO,Z,X,Y,(.018,.017,.031),.49,.006,.015,.0031)
                                rod("steel",(0,-.033,0),(0,-.030,0),.010,24)
                        else:
                            center=(.015,.045,0)
                            pillow(mat,center,(.033,.015,.017),.60,32,18)
                            stitches(center,X,Y,Z,(.033,.015,.017),.60,.004,.025,.0037)
                            stitches(center,X,Z,Y,(.033,.017,.015),.60,.009,.025,.0034)
                            box("thread",(0,.060,0),(.009,.0014,.003))
                            for i in range(4):
                                box("rubber",(.011+.004*i,.0597,0),(.001,.0007,.010))
    with m.local((-.205,-.061,1.295)):
        box("black",ZERO,(.051,.019,.189))
        plaque("trim",(.004,.010,-.059),Z*.038,X*.007)
        with m.animate(ZERO,(None,-.068*Z,.068*Z,-1,1,CONTROLS+"elevator_trim")):
            pillow("green",(.012,.019,0),(.017,.014,.014),.48,12)
    # Yellow release pull under the left side of the binnacle.
    with m.local((-.158,.014,.988)):
        rod("rubber",(0,0,-.320),(0,0,-.188),.012)
        rod("steel",(0,0,-.188),(0,0,.026),.008)
        # Turned T grip. The two lands catch light at the finger stops.
        ring("sleeve",.006,.009,.012,.009,20)
        ring("rim",.012,.009,.021,.010,20)
        for side in (-1,1):
            with m.local((0,0,.028),rot(Y,90*side)):
                profile=[(0,10.5),(22,10.5),(24,10.9),(26,11.8),(27,11.8),
                         (27.4,11.4),(28.1,11.4),(28.5,11.8),(30,11.8),
                         (32.5,11.1),(34.3,9.3),(35,6.8)]
                for j,((z,r),(z1,r1)) in enumerate(zip(profile,profile[1:])):
                    ring("rim" if j==5 else "gold",z*.001,r*.001,z1*.001,r1*.001,20)
                disc("gold",.035,.0068,20)
        # Wrap the lettering over the grip instead of floating a flat tag.
        for j in range(8):
            uv=[(0,j/8),(1,j/8),(1,(j+1)/8),(0,(j+1)/8)]
            normals=[Y*sin(v-.29)+Z*cos(v-.29) for _,v in uv]
            m.face("hook",[(u-.5)*.042*X+.028*Z+.01062*n for (u,v),n in zip(uv,normals)],normals,uv)


if __name__=="__main__":
    make_materials()
    panel()
    cockpit_tub()
    seat()
    stick()
    handles()
    m.write()
    glass()
    export_screen()
