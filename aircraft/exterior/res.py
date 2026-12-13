"""Standalone JS3 RES visual assembly. All distances in metres, +Z aft."""
import numpy as np
from PIL import Image, ImageDraw
from build import Mesh, span, unit, xyz, move, floatstr, loft, PROFILE, OUT, X, Y, Z, TAU
from paint import FINISHES, tile, mark, INK, RED, WHITE

DEPLOY = "soaringlab/res/deployment"
ANGLE = "soaringlab/res/angle"
HUB = np.array([0.,1.300,2.750])
PIVOT = np.array([0.,.272,2.825])
res = Mesh("res")

def atlas():
    diffuse = Image.new("RGB",(2048,1024),WHITE)
    normal = Image.new("RGBA",diffuse.size,(128,128,0,222))
    paint = ImageDraw.Draw(diffuse)
    spec = ImageDraw.Draw(normal)
    for i,(part,(rgb,metal,gloss)) in enumerate(FINISHES.items()):
        x,y = (a//2 for a in tile(i))
        bounds = (x,y,x+140,y+98)
        paint.rectangle(bounds,rgb)
        spec.rectangle(bounds,(128,128,metal,gloss))
        if part == "carbon":
            v,u = np.mgrid[:98,:140]
            twill = np.where((u//3+v//3)%4<2,np.cos(u*2.09),np.sin(v*2.09))
            col = np.array([38,45,55])+twill[:,:,None]*6
            grad = np.stack((128+4*twill,128-4*twill,12+6*twill,148+15*twill),axis=2)
            diffuse.paste(Image.fromarray(col.astype("uint8")),(x,y))
            normal.paste(Image.fromarray(grad.astype("uint8")),(x,y))
    # View-dependent mirrored UVs align the two liveries with the base airframe.
    for k in range(2):
        x = k*480
        paint.polygon([(x+27,925),(x+173,64),(x+240,66),(x+60,925)],INK)
        paint.polygon([(x+66,925),(x+155,300),(x+296,60),(x+257,275)],RED)
        paint.polygon([(x+92,925),(x+315,255),(x+197,889)],INK)
        mark(diffuse,(x+236,664,x+415,735),"RES",INK,k)
        mark(diffuse,(x+236,752,x+415,786),"ELECTRIC",INK,k)
    diffuse.save(OUT/"res.png")
    normal.save(OUT/"res_NML.png")

def motion(pivot, axis, keys):
    commands = [move(pivot),f"ANIM_rotate_begin {floatstr(unit(axis))} {DEPLOY}"]
    commands += [f"ANIM_rotate_key {key} {value}" for key,value in keys]
    commands += ["ANIM_rotate_end",move(-pivot)]
    return res.motion(*commands)

def lathe(origin, axis, rows, mat, n=36):
    """Surface of revolution around a directed axis. The rows run fore to aft."""
    ref = np.eye(3)[np.argmin(abs(axis))]
    u = unit(np.cross(axis,ref))
    v = np.cross(axis,u)
    a = span(0,TAU,n+1)[None,:,None]
    t,r = np.asarray(rows).T[:, :, None, None]
    pts = origin + axis*t + r*(u*np.cos(a) + v*np.sin(a))
    res.grid(pts,-u,mat,True)

def ring(c,axis,rad,mat,inner=.0001,n=36):
    ref = np.eye(3)[np.argmin(abs(axis))]
    u = unit(np.cross(axis,ref))
    v = np.cross(axis,u)
    a = span(0,TAU,n+1)[None,:,None]
    pts = c + span(inner,rad,2)[:,None,None]*(u*np.cos(a)+v*np.sin(a))
    res.grid(pts,axis,mat,True)

def cylinder(c,axis,length,rad,mat,n=32):
    lathe(c,axis,[(0,rad),(length,rad)],mat,n)
    ring(c,-axis,rad,mat,n=n)
    ring(c+axis*length,axis,rad,mat,n=n)

def fairing():
    # A teardrop-shaped composite pylon under the pancake motor.
    first = len(res.verts)
    stations = [
        # elevation, leading edge z, chord, half-thickness
        (.076,2.758,.195,.041),(.230,2.777,.203,.045),
        (.302,2.789,.194,.040),(.375,2.802,.163,.035),
        (.765,2.812,.142,.029),(.900,2.806,.161,.036),
        (1.015,2.797,.213,.058),(1.060,2.800,.196,.064)]
    y = span(.076,1.060,48)[:,None]
    start,chord,w = loft(y,stations)
    t = span(0,np.pi,31)
    f = (1-np.cos(t))/2
    z = start+f*chord
    for s in (-1,1):
        x = s*w*np.sin(t)*(1.33-.80*f)
        u = (36+480*(s+1)/2+f*398)*2
        v = (970-(y-.232)*1050).clip(20,983)*2
        res.grid(xyz(x,y,z),X*s,(u,v))
        # Cable sleeve and hold-down fasteners on either side of the root fitting.
        res.tube([(.024*s,.265,2.812),(.036*s,.355,2.818),(.016*s,.495,2.840)],
                 .006,"seal",12)
        for yy in (.306,.342,.908,.937):
            c = np.array([s*(.034 if yy<.5 else .036),yy,2.855])
            cylinder(c,s*X,.006,.0053,"aluminum",12)
            cylinder(c+s*X*.006,s*X,.0009,.0026,"void",6)
    for vt in res.verts[first:]:
        vt[1] += HUB[1]-1.080
    # Lateral hinge housing and the lower anchor of the mast.
    cylinder(PIVOT-X*.065,X,.130,.044,"lip")
    for s in (-1,1):
        cylinder(PIVOT+s*X*.065,s*X,.009,.030,"aluminum")
        cylinder(PIVOT+s*X*.074,s*X,.004,.019,"seal",6)
        cylinder(PIVOT+s*X*.078,s*X,.004,.010,"bolt",6)

def motor():
    # Short annular motor shell, alloy bands, staggered ventilation and aft cowl.
    for a,b,r,mat in [
        (.012,.039,.027,"bolt"),(.039,.049,.093,"lip"),
        (.049,.054,.101,"bolt"),(.054,.056,.104,"brake"),
        (.056,.121,.104,"navy"),(.121,.126,.105,"lip"),
        (.126,.134,.101,"aluminum")]:
        cylinder(HUB+Z*a,Z,b-a,r,mat,54)
    for i in range(24):
        a = TAU*i/24
        d = np.sin(a)*X+np.cos(a)*Y
        tangent = np.cos(a)*X-np.sin(a)*Y
        if np.cos(a)>-.87:
            t = span(-1,1,15)[:,None]
            col = span(-1,1,5)[None,:]
            patch = HUB+Z*(.085+.022*t[:,:,None]) + .1042*d
            half = .0068*np.sqrt(1-.993*t**6)
            res.grid(patch+tangent*(col*half)[:,:,None],d,"void")
        if i%2==0:
            cylinder(HUB+.073*d+.039*Z,-Z,.0035,.0057,"bolt",12)
            ring(HUB+.073*d+.0354*Z,-Z,.0026,"void",n=6)
        # Concentric flutes on the motor face outline the shaft.
        res.tube([HUB+.033*d+.037*Z,HUB+.064*d+.037*Z+.005*tangent],.002,"seal",8)
    lathe(HUB,Z,[(.132,.098),(.14,.100),(.163,.099),(.185,.095),(.201,.08),
                  (.214,.060),(.222,.037),(.224,.019),(.225,.007),(.2255,.0003)],"gel",56)
    lathe(HUB,Z,[(.156,.1002),(.159,.1002)],"seal",56)
    for i in range(8):
        a = TAU*i/8
        d = np.sin(a)*X+np.cos(a)*Y
        cylinder(HUB+Z*.187+.094*d,d,.0028,.0038,"lip",12)

def blades():
    # Radial blade planform with changing chord, local twist and raked tips.
    table = [
        (.016,.045,0,28,.27),(.056,.043,0,31,.27),
        (.108,.058,.002,34,.18),(.192,.075,.004,29,.145),
        (.338,.072,.002,19,.12),(.466,.057,-.004,14,.105),
        (.567,.038,-.019,11,.095),(.591,.024,-.026,10,.088),
        (.600,.002,-.030,10,.082)]
    for s in (-1,1):
        for lo,hi,mat in [(.016,.105,"seal"),(.105,.516,"carbon"),
                          (.516,.529,"gel"),(.529,.546,"carbon"),
                          (.546,.580,"brake"),(.580,.600,"gel")]:
            r = span(lo,hi,1+max(3,round((hi-lo)*76)))[:,None]
            c,sweep,theta,thick = loft(r,table)
            t = span(0,TAU,29)
            dx = c*.5*np.cos(t)
            dz = thick*c*.5*np.sin(t)*(1+.27*np.cos(t))
            angle = np.radians(theta)
            x = sweep+dx*np.cos(angle)-dz*np.sin(angle)
            z = dz*np.cos(angle)+dx*np.sin(angle)
            pts = HUB+xyz(s*x,s*r,z)
            res.grid(pts,-s*X,mat,True)
            if lo==.105:
                res.tube(pts[:,0],.00073,"lip",6)
    cylinder(HUB-.028*Z,Z,.045,.053,"lip")
    cylinder(HUB-.032*Z,Z,.004,.047,"bolt")
    cylinder(HUB-.037*Z,Z,.006,.026,"seal")
    cylinder(HUB-.042*Z,Z,.005,.021,"aluminum",12)
    for i in range(6):
        a = TAU*i/6
        c = HUB-.032*Z+.036*(X*np.cos(a)+Y*np.sin(a))
        cylinder(c,-Z,.005,.006,"lip",6)
        ring(c-.0052*Z,-Z,.0028,"void",n=6)

def covers():
    # The base fuselage remains shared with the pure sailplane. A black gasket
    # follows its loft under two offset shells to suggest depth in transit.
    for s in (-1,1):
        z = np.r_[2.56,span(2.563,4.537,60),4.54][:,None]
        r,lo,hi,_ = loft(z,PROFILE)
        width = np.interp(z,[2.56,2.91,3.81,4.54],[.136,.129,.107,.055])
        x = s*width*span(0,1,16)
        y = (hi+lo+(hi-lo)*np.sqrt(1-(x/r)**2))*.5
        outer = xyz(x,y,z)
        res.grid(outer+.0014*Y,Y,"seal")
        pivot = outer[0,-1]
        axis = outer[-1,-1]-pivot
        keys = [(0,0),(.04,-17*s),(.13,-101*s),(.16,-111*s),
                (.84,-111*s),(.87,-101*s),(.96,-17*s),(1,0)]
        with motion(pivot,axis,keys):
            edge = outer[1:-1,:,:].copy()
            edge[:,:,0] += .0014*s
            top = edge+.005*Y
            bottom = edge+.002*Y
            res.grid(top,Y,"gel")
            res.grid(bottom,-Y,"carbon")
            for j,d in [(0,-1),(-1,1)]:
                res.grid(np.stack([bottom[:,j],top[:,j]]),d*s*X,"lip")
                res.grid(np.stack([bottom[j],top[j]]),d*Z,"lip")
            for row in (3,14,31,47,57):
                p = top[row,-2]
                cylinder(p,Y,.0013,.0031,"lip",8)
                ring(p+.0014*Y,Y,.0014,"seal",n=6)

if __name__=="__main__":
    OUT.mkdir(parents=True,exist_ok=True)
    atlas()
    covers()
    with res.motion(f"ANIM_hide 0 0.175 {DEPLOY}"):
        keys = [(0,90),(.16,90),(.25,85),(.45,57),(.65,23),(.78,4),(.84,0),(1,0)]
        with motion(PIVOT,X,keys):
            fairing()
            motor()
            with res.rotate(HUB,Z,(0,-360),(0,360),ANGLE):
                blades()
    res.save()
