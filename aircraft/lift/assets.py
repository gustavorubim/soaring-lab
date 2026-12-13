"""Rebuild the original, instanced OBJ8 training symbols using Python + Pillow."""
import math
from pathlib import Path
from PIL import Image

DEST = Path(__file__).resolve().parents[1]/"JS3/plugins/SoaringLift/markers"
DEST.mkdir(parents=True,exist_ok=True)
palette = ["#51f293","#ffac49","#e0edf6","#24c9fd","#ccf7ff"]
image = Image.new("RGB",(128,128))
for k,colour in enumerate(palette):
    image.paste(colour,(16*k,0,16*k+16,128))
image.save(DEST/"colors.png")
image.point(lambda c: round(c*.62)).save(DEST/"night.png")
vertices = []

def triangle(a,b,c,tint):
    u,v = [q-p for p,q in zip(a,b)], [q-p for p,q in zip(a,c)]
    n = [v[(i+1)%3]*u[(i+2)%3]-v[(i+2)%3]*u[(i+1)%3] for i in range(3)]
    norm = math.hypot(*n)
    assert norm > .0001
    for p,(dx,dy) in zip((a,b,c),[(-.02,.1),(.02,.1),(0.,-.1)]):
        vertices.append("VT " + " ".join(f"{k:.5f}" for k in
                        [*p,*(f/norm for f in n),(tint+.5)/8+dx,.5+dy]))

def quad(a,b,c,d,tint):
    triangle(a,b,c,tint)
    triangle(a,c,d,tint)
    triangle(c,b,a,tint)
    triangle(d,c,a,tint)

def save(name):
    count = len(vertices)
    output = ["I","800","OBJ","TEXTURE colors.png","TEXTURE_LIT night.png",
              "GLOBAL_no_shadow",f"POINT_COUNTS {count} 0 0 {count}",*vertices]
    rows = count//10
    for k in range(0,rows*10,10):
        output.append("IDX10 "+" ".join(map(str,range(k,k+10))))
    output.extend(f"IDX {k}" for k in range(rows*10,count))
    output.extend(["ATTR_LOD 0 5000",f"TRIS 0 {count}"])
    (DEST/(name+".obj")).write_text("\n".join(output)+"\n",encoding="ascii",newline="\n")
    vertices.clear()

def point(radius,t,y):
    return radius*math.cos(t), y, radius*math.sin(t)

for k,name in enumerate(("climb","sink","level")):
    # Faceted, visible from either side, with sharp silhouettes at distance.
    for i in range(8):
        a = point(1.45, i*math.tau/8,0)
        b = point(1.45,(i+1)*math.tau/8,0)
        triangle(a,b,(0,1.75,0),k)
        triangle(b,a,(0,-1.75,0),k)
    save(name)

for y in range(-225,301,75):
    for i in range(40):
        a,b = i*math.tau/40,(i+.68)*math.tau/40
        quad(point(100,a,y-.63),point(100,a,y+.63),point(100,b,y+.63),point(100,b,y-.63),3)
        quad(point(99.2,a,y),point(100.8,a,y),point(100.8,b,y),point(99.2,b,y),3)
    # Repeated chevrons identify the artificial column, even without color.
    for a in (0,math.pi/2):
        for side in (-1,1):
            quad(point(0,a,y+8),point(0,a,y+12),
                 point(10*side,a,y+3),point(10*side,a,y-1),4)
save("practice")
