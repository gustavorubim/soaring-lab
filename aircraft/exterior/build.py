"""Parametric JS3 18 m exterior. Run with Python, Pillow and NumPy from any cwd."""
from pathlib import Path
from contextlib import contextmanager, ExitStack
import numpy as np
from paint import paint, FINISHES, tile

OUT = Path(__file__).resolve().parents[1] / "JS3" / "objects"
TAU = 2*np.pi
X, Y, Z = np.eye(3)
span = np.linspace

def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)

def xyz(*v):
    return np.stack(np.broadcast_arrays(*v), axis=-1)

def floatstr(values):
    return " ".join(f"{v:.7f}".rstrip("0").rstrip(".") for v in values)

class Mesh:
    def __init__(self, name):
        self.name = name
        self.verts = []
        self.ids = []
        self.draw = []
        self.base = 0

    def flush(self):
        if self.base < len(self.ids):
            self.draw.append(f"TRIS {self.base} {len(self.ids)-self.base}")
            self.base = len(self.ids)

    @contextmanager
    def motion(self, *items):
        self.flush()
        self.draw.extend(("ANIM_begin", *items))
        yield
        self.flush()
        self.draw.append("ANIM_end")

    def rotate(self, pivot, axis, degrees, values, ref):
        return self.motion(move(pivot),
            f"ANIM_rotate {floatstr(unit(axis))} {floatstr(degrees)} {floatstr(values)} {ref}",
            move(-np.array(pivot)))

    def grid(self, pts, face, tex, closed=False):
        """Link two parametric axes, picking outward normals and clockwise triangles."""
        m,n,_ = pts.shape
        du, dv = np.gradient(pts, axis=(0,1))
        if closed:
            dv[:,0] = dv[:,-1] = (pts[:,1] - pts[:,-2]) / 2
        normals = unit(np.cross(du,dv))
        reverse = np.dot(normals[m//2,n//2], face) < 0
        if reverse:
            normals *= -1
        assert np.min(np.linalg.norm(normals,axis=2)) > .99
        if isinstance(tex,str):
            x,y = tile(list(FINISHES).index(tex))
            tex = (span(x+32,x+248,n)[None,:],span(y+36,y+160,m)[:,None])
        uv = np.broadcast_to(xyz(tex[0]/4096,1-tex[1]/2048),(m,n,2))
        a = np.arange(m*n).reshape(m,n)[:-1,:-1].ravel()+len(self.verts)
        tris = np.stack([a,a+1,a+n, a+1,a+n+1,a+n],axis=1).reshape(-1,3)
        self.ids.extend((tris[:,::-1] if reverse else tris).flatten().tolist())
        self.verts.extend(np.concatenate([pts,normals,uv],axis=-1).reshape(-1,8))

    def tube(self, path, r, tex, count=10):
        path = np.array(path)
        axis = unit(np.gradient(path,axis=0))
        ref = np.eye(3)[np.argmin(np.abs(axis).max(axis=0))]
        a = unit(np.cross(axis,ref))[:,None]
        b = unit(np.cross(axis,a[:,0]))[:,None]
        q = span(0,TAU,count+1)[None,:,None]
        normals = a*np.cos(q)+b*np.sin(q)
        self.grid(path[:,None]+r*normals,normals[len(path)//2,count//2],tex,True)

    def save(self):
        self.flush()
        pts = np.array(self.verts)
        assert np.isfinite(pts).all() and np.min(pts[:,6:])>=0 and np.max(pts[:,6:])<=1
        assert max(self.ids) < len(pts)
        # Check exported precision and winding, including both canopy skins.
        a,b,c = np.round(pts,6)[np.array(self.ids).reshape(-1,3)].transpose(1,0,2)
        normal = np.cross((b-a)[:,:3],(c-a)[:,:3])
        assert np.all(np.sum(normal*(a+b+c)[:,3:6],axis=1)<0)
        if self.name == "exterior":
            span_m,_,length_m = np.ptp(pts[:,:3],axis=0)
            assert abs(span_m-18)<.005 and abs(length_m-6.86)<.005
        hdr = ["I","800","OBJ", "", f"TEXTURE {self.name}.png",
               f"TEXTURE_NORMAL {self.name}_NML.png","NORMAL_METALNESS","GLOBAL_specular 1.0"]
        if self.name.endswith("glass"):
            hdr += ["BLEND_GLASS","GLOBAL_no_shadow"]
        hdr += [f"POINT_COUNTS {len(pts)} 0 0 {len(self.ids)}"]
        with (OUT/(self.name+".obj")).open("w",encoding="ascii",newline="\n") as f:
            f.write("\n".join(hdr)+"\n")
            np.savetxt(f,pts,fmt="VT %.6f %.6f %.6f %.5f %.5f %.5f %.7f %.7f")
            lim = len(self.ids)//10*10
            np.savetxt(f,np.array(self.ids[:lim]).reshape(-1,10),fmt="IDX10 "+" ".join(["%d"]*10))
            for idx in self.ids[lim:]:
                f.write(f"IDX {idx}\n")
            f.write("\n".join(self.draw)+"\n")
        print(self.name, len(pts), "vertices,",len(self.ids)//3,"triangles")

def move(offset):
    pos = floatstr(offset)
    return f"ANIM_trans {pos} {pos} 0 0 none"

shell = Mesh("exterior")
glass = Mesh("exterior_glass")

# z station, half beam, keel, crown, canopy cutout. Port and starboard are lofted
# separately for correctly reading the tail number on either side.
PROFILE = [
    (0,.003,-.003,.003,.003),(.008,.048,-.046,.032,.032),
    (.04,.095,-.092,.063,.063),(.14,.152,-.151,.108,.108),
    (.32,.201,-.203,.169,.169),(.48,.222,-.237,.216,.2159),
    (.6,.237,-.256,.255,.106),(.75,.252,-.275,.301,.077),
    (.9,.267,-.291,.349,.070),(1,.280,-.302,.385,.072),
    (1.25,.306,-.320,.476,.079),(1.45,.320,-.327,.531,.090),
    (1.65,.324,-.333,.555,.113),(1.8,.318,-.332,.555,.135),
    (1.94,.309,-.327,.551,.186),(2,.304,-.324,.546,.269),
    (2.04,.299,-.320,.542,.5419),(2.18,.282,-.292,.526,.526),
    (2.37,.251,-.238,.507,.507),(2.75,.199,-.119,.475,.475),
    (3.25,.148,.027,.435,.435),(3.86,.115,.111,.398,.398),
    (4.8,.090,.164,.366,.366),(5.54,.077,.185,.342,.342),
    (5.94,.076,.172,.354,.354),(6.18,.066,.144,.361,.361),
    (6.46,.047,.174,.356,.356),(6.66,.028,.213,.324,.324),
    (6.776,.002,.255,.259,.259)]

def loft(z, table):
    """Piecewise monotone Hermite splines, suppressing oscillations near knots."""
    s,*columns = np.array(table).T
    i = np.clip(np.searchsorted(s,z)-1,0,len(s)-2)
    h = s[i+1]-s[i]
    t = (z-s[i])/h
    for c in columns:
        d = np.diff(c)/np.diff(s)
        v = np.r_[d[0],np.where(d[1:]*d[:-1]>0,
                  2*d[1:]*d[:-1]/np.where(d[1:]+d[:-1]==0,1,d[1:]+d[:-1]),0),d[-1]]
        yield c[i]+(c[i+1]-c[i])*t*t*(3-2*t) + h*t*(1-t)*((1-t)*v[i]-t*v[i+1])

def section(z, side, angle):
    r,lo,hi,sill = loft(z,PROFILE)
    return xyz(side*r*np.sin(angle),(hi+lo+(hi-lo)*np.cos(angle))/2,z)

def cut(z):
    r,lo,hi,sill = loft(z,PROFILE)
    return np.arccos(np.clip((2*sill-hi-lo)/(hi-lo),-1,1))

def canopy(obj):
    return obj.rotate([0,.08,.48],X,(0,-58),(0,1),"sim/flightmodel2/misc/canopy_open_ratio")

def body():
    canopy_z = 1.26-.78*np.cos(span(0,np.pi,85))
    z = np.r_[span(0,np.sqrt(.48),26)[:-1]**2,canopy_z,span(2.04,6.776,106)[1:]][:,None]
    phi = cut(z)
    # Pin the decorative stripe to the shoulder and tail boom, preserving
    # the lettering scale when the aft body stations change.
    offset = next(loft(z,[(0,0),(1.8,0),(2.0,.006),(2.37,.064),(2.75,.146),
                          (3.25,.203),(3.86,.238),(4.8,.236),(5.54,.214),(6.776,.171)]))
    for s in (-1,1):
        f = span(0,1,49)
        hull = section(z,s,phi*(1-f)+np.pi*f)
        shell.grid(hull,s*X,(32+z*580,296+240*(s+1)-(hull[:,:,1]-offset)*477))
        c = canopy_z[:,None]
        a = cut(c)
        dome = section(c,s,a*f)
        with canopy(glass):
            glass.grid(dome,Y,"gel")
            glass.grid(dome,-Y,"gel")
        rail = dome[:,-1,:].copy()
        rail[[0,-1],0] = -.0005*s
        shell.tube(rail,.010,"seal",12)
        # Inward fuselage wall, dark above the cockpit liner.
        inside = z[(z[:,0]>.25)&(z[:,0]<2.58)]
        end = cut(inside)
        angle = end+(np.pi-end)*span(0,.97,25)
        liner = section(inside,s,angle)
        liner[:,:,0] *= .985
        liner[:,:,1] -= .006*np.cos(angle)
        shell.grid(liner,-s*X,"carbon")
        with canopy(shell):
            shell.tube(rail+xyz(.002*s*np.sin(a.ravel()),.004,0),.010,"gel",16)
            shell.tube(rail+xyz(-.006*s*np.sin(a.ravel()),.007,-.004*np.cos(a.ravel())),.009,"seal",12)
            # Trim on the internal pilot ventilation hatch.
            if s < 0:
                t = span(0,TAU,81)
                zz = 1.333+.128*np.sign(np.cos(t))*np.abs(np.cos(t))**.42
                aa = 1.22+.208*np.sign(np.sin(t))*np.abs(np.sin(t))**.42
                shell.tube(section(zz,s,aa),.0020,"lip")
                shell.tube(section(np.array([1.419,1.419]),s,np.array([1.15,1.31]))+X*.004,.006,"gel")
        # Static ports set flush in the aft fuselage.
        for z0 in (3.351,3.406):
            circ = span(0,TAU,17)
            deck = section(z0+.006*np.cos(circ),s,np.pi*.5+.035*np.sin(circ))
            shell.tube(deck,.0016,"lip",6)
            shell.grid(np.stack([deck,deck.mean(0)+.12*(deck-deck.mean(0))])+X*s*.0006,s*X,"void")
    for z0,face in ((.268,Z),(2.55,-Z)):
        a = span(0,TAU,41)
        shell.grid(section(np.array(z0),1,a)[None,:,:]*np.array([
            [[.001,.001,1]], [[.993,.985,1]]]),face,"carbon")
    # Close off the wing carry-through behind the headrest.
    for s in (-1,1):
        z = span(2.040,2.435,18)[:,None]
        r,lo,hi,_ = loft(z,PROFILE)
        h = hi-.009
        w = .991*r*np.sqrt(1-((2*h-hi-lo)/(hi-lo))**2)
        shell.grid(xyz(s*w*span(0,1,5),h,z),Y,"carbon")
        y = span(-.043,h[0,0],26)[:,None]
        width = .991*r[0]*np.sqrt(1-((2*y-hi[0]-lo[0])/(hi[0]-lo[0]))**2)
        shell.grid(xyz(s*width*span(0,1,5),y,2.04),-Z,"carbon")
    with canopy(shell):
        q = np.array([0,.338,.855])
        shell.tube([q-X*.019,q+X*.019],.005,"felt")
        # Rotate the wool in the local tangent plane of the forward transparency.
        with shell.rotate(q,(0,1,-.355),(-70,70),(-70,70),"sim/flightmodel2/misc/yaw_string_angle"):
            t = span(0,1,21)
            shell.tube(q+xyz(.0017*np.sin(13*t),.056*t+.003*t*t,.149*t),.0021,"wool")
    # Nose air inlet and brushed rim.
    a = span(0,TAU,41)
    shell.tube(xyz(.037*np.cos(a),.025*np.sin(a),.003),.0038,"lip")
    shell.grid(xyz(span(.0001,.037,2)[:,None]*np.cos(a),
                   span(.0001,.025,2)[:,None]*np.sin(a),.002),-Z,"void")

WING = [
    # Span, leading edge height, leading edge Z, chord, t/c
    (0,.408,2.080,.780,.135), (3,.488,2.100,.680-.005/6,.122),
    (6,.630,2.235,.500,.110), (7.5,.815,2.355,.340,.100),
    (8.5,1.010,2.472,.244,.091), (8.8,1.145,2.535,.210,.083),
    (8.882,1.204,2.614,.187,.081), (8.940,1.305,2.745,.148,.079),
    (8.990,1.521,2.917,.098,.079), (9,1.550,2.945,.090,.080)]
STAB = [(0,1.420,6.260,.500,.115),(.66,1.428,6.314,.428,.102),
        (1.06,1.434,6.393,.315,.090),(1.15,1.435,6.420,.280,.084)]
FIN = [(.189,0,5.785,1.075,.125),(.365,0,5.944,.916,.124),
       (.72,0,6.062,.795,.116),(1.33,0,6.240,.596,.107),
       (1.428,0,6.270,.560,.11)]

def foil(table, s, u, t, sign):
    """Analytic visual airfoil, with local tilt for the seamless winglet."""
    h,le,c,thick = loft(u,table)
    yp = 5 * thick * (.2969*np.sqrt(t)-.126*t-.3516*t**2+.2843*t**3-.1015*t**4)
    if table is WING:
        camber = .023 * 4*t*(1-t)
        incidence = np.radians(np.interp(u,[0,3,6,7.5,8.8,9],[2.55,2.5,2.1,1.45,.6,0]))
        angle = np.arctan((next(loft(u+.0001,table))-next(loft(u-.0001,table)))/.0002)
    else:
        camber, incidence, angle = 0, 0, 0
    d = (sign*yp+camber)*c
    z = le+c*t
    if table is FIN:
        return xyz(d,u,z)
    return xyz(s*(u-d*np.sin(angle)), h+d*np.cos(angle)-t*c*incidence, z)

def foilstrip(table,s,u,front,rear,tex,cap0=False,cap1=False):
    # Joined leading edge at t=0, straight hinge closure at t>0.
    steps = 23 if front == 0 else 7
    a = np.arccos(1-2*front)
    b = np.arccos(1-2*rear)
    t = (1-np.cos(span(a,b,steps)))/2
    above = X if table is FIN else Y
    out = Y if table is FIN else s*X
    for sign in (1,-1):
        pts = foil(table,s,u[:,None],t,sign)
        mat = tex
        if table is WING:
            row = 1792 if s<0 and sign<0 else 1536
            mat = (24+u[:,None]*448,row+t*220)
        elif table is FIN:
            mat = (24+512*(sign+1)+800*(pts[:,:,2]-5.76),1470-400*(pts[:,:,1]-.21))
        shell.grid(pts,above*sign,mat)
    # Thin faces closing all the cut surfaces. Avoid a singular grid at the LE.
    for q,end in [(front,-1),(rear,1)]:
        if q>0:
            pts = foil(table,s,u[:,None],np.array(q),np.array([-1,1]))
            shell.grid(pts,end*Z,"lip" if q<1 else "gel")
    for j,show in ((0,cap0),(-1,cap1)):
        if show:
            pts = foil(table,s,u[j],np.maximum(t,.0000001),np.array([[-1],[1]]))
            shell.grid(pts,(-1 if j==0 else 1)*out,tex)

def bent_wing(s,k,hinge,spans):
    # Nested elastic sections preserve each outboard hinge in the parent frame.
    with ExitStack() as stack:
        for i,(lo,hi,idx,name) in enumerate(spans):
            pivot=foil(WING,s,np.array([lo]),.35,0)[0]
            slope=(.24,.50,.45,.27)[i]*s
            stack.enter_context(shell.rotate(pivot,Z,(-2*slope,4*slope),(-2,4),"soaringlab/wing/flex"))
            foilstrip(WING,s,span(lo,hi,24),0,hinge-.001,"gel",False,False)
            p=foil(WING,s,np.array([lo,hi]),hinge,0)
            ref=f"sim/flightmodel2/wing/{name}_deg[{idx+k}]"
            with shell.rotate(p[0],(p[1]-p[0])*s,(-70,70),(-70,70),ref):
                foilstrip(WING,s,span(lo+.0005,hi-.0005,19),hinge+.001,1,"gel",True,True)
            if i==0:brakes(s)
        foilstrip(WING,s,span(8.8,9,34),0,1,"navy",False,True)

def surfaces():
    for s,k in [(-1,0),(1,1)]:
        for table,hinge,spans in [
                (WING,.755,[(.294,3,0,"flap1"),(3,6,2,"flap1"),
                            (6,7.5,4,"aileron1"),(7.5,8.8,4,"aileron1")]),
                (STAB,.682,[(.033,1.15,8,"elevator1")]),
                (FIN,.670,[(.210,1.428,10,"rudder1")])]:
            if table is FIN and s<0:
                continue
            # Fillet through the body and a single smooth fixed section per wing.
            start = {id(WING):.051,id(STAB):0,id(FIN):.189}[id(table)]
            if table is WING:
                foilstrip(table,s,span(start,spans[0][0],5),0,hinge-.001,"gel",False,False)
                foilstrip(table,s,span(start,spans[0][0],4),hinge,1,"gel",False,True)
                bent_wing(s,k,hinge,spans)
                continue
            u = span(start,spans[-1][1],34)
            foilstrip(table,s,u,0,hinge-.001,"gel",False,table is not WING)
            foilstrip(table,s,span(start,spans[0][0],4),hinge,1,"gel",False,True)
            for lo,hi,idx,name in spans:
                q = np.array([lo,hi])
                p = foil(table,s,q,hinge,0)
                axis = (p[1]-p[0]) * (1 if table is FIN else s)
                slot = idx + (0 if table is FIN else k)
                ref = f"sim/flightmodel2/wing/{name}_deg[{slot}]"
                with shell.rotate(p[0],axis,(-70,70),(-70,70),ref):
                    foilstrip(table,s,span(lo+.0005,hi-.0005,19),hinge+.001,1,"gel",True,True)


def slab(c,a,b,d,tex):
    axes = np.array([a,b,d])
    for j in range(3):
        n,u,v = np.roll(axes,-j,axis=0)
        for sign in (-1,1):
            shell.grid(c + n*sign + u*np.array([-1,1])[None,:,None]
                       + v*np.array([-1,1])[:,None,None],n*sign,tex)

def brakes(s):
    tip = 2.93
    inner = 1.35
    ends = np.array([inner,tip])
    a,b = foil(WING,s,ends,.474,1)
    c = (a+b)/2
    radius = (b-a)/2
    command = "sim/flightmodel2/controls/speedbrake_ratio"
    slab(c+Y*.0017,radius,.001*Y,.022*Z,"seal")
    for level in (1,2):
        dy = .048 * level
        with shell.motion(f"ANIM_trans 0 0 0 0 {dy} 0 0 1 {command}"):
            slab(c-Y*.025+Z*(.009*level-.014),radius,.023*Y,.003*Z,"brake")
            for f in [-.75,.75]:
                slab(c+radius*f-Y*.026+Z*(.009*level-.011),.013*X,.026*Y,.002*Z,"lip")
            if level == 2:
                slab(c+Y*.003,radius,.0016*Y,.020*Z,"gel")

def wheel(center,r,w,idx):
    # Torus tyre and separate alloy rim, with sidewall, dark recesses and hub bolts.
    def lathe(profile,tex,face):
        off,radius = np.array(profile).T[:,:,None]
        a = span(0,TAU,49)
        shell.grid(center+xyz(off*w,radius*r*np.cos(a),radius*r*np.sin(a)),face,tex,True)

    with shell.rotate(center,X,(0,360),(0,360),f"sim/flightmodel2/gear/tire_rotation_angle_deg[{idx}]"):
        lathe([(-.85,.48),(-1,.61),(-.99,.76),(-.85,.91),(-.58,.98),(-.32,.99),
               (0,1),(.32,.99),(.58,.98),(.85,.91),(.99,.76),(1,.61),(.85,.48)],"tyre",-Y)
        for s in (-1,1):
            lathe([(s*1.02,.01),(s*1.015,.22),(s*.89,.26),(s*.86,.445),
                   (s*.99,.46),(s*.99,.52)],"aluminum",s*X)
            lathe([(s*1.03,.005),(s*1.03,.19)],"lip",s*X)
            for t in span(0,TAU,7)[:-1]:
                c = center+np.array([s*.88*w,np.cos(t)*.347*r,np.sin(t)*.347*r])
                slab(c,X*w*.065,Y*r*.029,Z*r*.029,"bolt")

def gear():
    main = np.array([0,-.035,2.245])
    wheel(np.array([0,.087,6.13]),.085,.028,1)
    for s in (-1,1):
        p = np.array([s*.033,.087,6.13])
        shell.tube([p,p+Y*.107+Z*.026],.012,"lip")
        slab(p,.014*X,.015*Y,.015*Z,"aluminum")
    deploy = "sim/flightmodel2/gear/deploy_ratio[0]"
    with shell.motion(f"ANIM_trans 0 0 0 0 -.335 -.015 0 1 {deploy}"):
        wheel(main,.175,.059,0)
        for s in (-1,1):
            a = main+.075*s*X
            shell.tube([a,a+Y*.20+Z*.10],.015,"aluminum")
            slab(a,.018*X,.021*Y,.021*Z,"lip")
    for s in (-1,1):
        z = span(2.021,2.445,18)[:,None]
        arc = np.pi-np.arcsin(.099/next(loft(z,PROFILE))) * span(.008,1,9)
        basic = section(z,s,arc)
        p = basic[0,-1]
        with shell.rotate(p,basic[-1,-1]-p,(0,86*s),(0,1),deploy):
            inner = basic-Y*.001
            outer = basic-Y*.005
            shell.grid(inner,Y,"carbon")
            shell.grid(outer,-Y,"gel")
            for j,d in [(0,-1),(-1,1)]:
                shell.grid(np.stack([inner[:,j,:],outer[:,j,:]]),s*d*X,"seal")
                shell.grid(np.stack([inner[j,:,:],outer[j,:,:]]),d*Z,"seal")

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True,parents=True)
    paint(OUT)
    body()
    surfaces()
    gear()
    shell.save()
    glass.save()
