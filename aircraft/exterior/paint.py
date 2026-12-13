"""Generate UV atlases for the Alpine Ember livery. Pixel units, origin top left."""
from pathlib import Path
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

SIZE = (4096, 2048)
WHITE, INK, RED = '#f3f6f8', '#10253c', '#ff481d'
ID = "N318SL"
# Paint, metalness, gloss. Blue and alpha channels encode X-Plane's material.
FINISHES = {
    "gel": (WHITE, 0, 221), "seal": ("#171f29", 0, 62),
    "carbon": ("#2c3542", 10, 125), "aluminum": ("#bbc1c7", 216, 173),
    "bolt": ("#dde2e7", 240, 210), "tyre": ("#252731", 0, 52),
    "brake": (RED, 0, 176), "void": ("#0a111b", 0, 23),
    "felt": ("#aebac6", 0, 78), "navy": (INK, 0, 214),
    "wool": ("#065ae0", 0, 12), "lip": ("#6e7984", 140, 170)
}

def tile(i):
    return 2080 + (i % 6) * 320, 992 + (i // 6) * 256

def mark(img, bounds, text, color, reverse=False, size=160):
    """Rasterize the lettering once. No font files in the exported aircraft."""
    path = os.environ.get("JS3_TYPEFACE", str(Path(os.environ.get("WINDIR", "C:/Windows"))
                                             / "Fonts/bahnschrift.ttf"))
    font = ImageFont.truetype(path, size=size)
    x0, y0, x1, y1 = font.getbbox(text)
    mask = Image.new("L", (x1 - x0, y1 - y0))
    ImageDraw.Draw(mask).text((-x0, -y0), text, fill=255, font=font)
    if reverse:
        mask = ImageOps.mirror(mask)
    x, y, r, b = bounds
    img.paste(color, bounds, mask.resize((r-x, b-y), Image.Resampling.LANCZOS))

def paint(folder):
    img = Image.new("RGB", SIZE, WHITE)
    p = ImageDraw.Draw(img)
    normal = Image.new("RGBA", SIZE, (128, 128, 0, 221))
    for i, (color, metal, gloss) in enumerate(FINISHES.values()):
        x, y = tile(i)
        box = (x, y, x+280, y+196)
        p.rectangle(box, color)
        ImageDraw.Draw(normal).rectangle(box, (128, 128, metal, gloss))
        if color == FINISHES["carbon"][0]:
            # Two-over-two twill on the interior return and wing carry-through.
            v, u = np.mgrid[:196,:280]
            phase = np.where((u//5+v//5)%4<2, u, v)*2*np.pi/5
            thread = np.cos(phase)
            rgb = np.array([44,53,66])+thread[:,:,None]*3
            img.paste(Image.fromarray(rgb.astype("uint8")),(x,y))
            nm = np.stack([128+5*np.sin(phase),128+4*thread,
                           np.full_like(u,metal),gloss+14*thread],axis=-1)
            normal.paste(Image.fromarray(nm.astype("uint8")),(x,y))
        if color in (FINISHES["aluminum"][0], FINISHES["bolt"][0]):
            # Fine, directional brushing on the wheel hubs and linkages.
            for k in range(196):
                striation = (k*37%17)-8
                ImageDraw.Draw(normal).line((x,y+k,x+280,y+k),(128,128+striation//3,metal,gloss+striation))

    for side in range(2):
        # The same wave is continuous across the belly, with lettering on both sides.
        row = side * 480
        def path(points):
            return [(32 + z*580, row + 296 - 477*y) for z, y in points]

        # Cumulative points on cubic curves for a thin, tapering coachline.
        def arc(a, b, c, d):
            pts = []
            for k in range(201):
                t = k / 200
                u = 1-t
                pts.append(tuple(u**3*w + 3*t*u*u*x + 3*t*t*u*y + t**3*z
                                 for w,x,y,z in zip(a,b,c,d)))
            return pts
        p.polygon(path(arc((.13,-.065), (1.13,.071), (1.52,-.28), (3.46,.039)) +
                       arc((3.46,.039), (1.62,-.425), (1.54,.024), (.13,-.065))), RED)
        p.polygon(path(arc((.34,-.03), (1.3,.103), (1.53,-.26), (3.65,.055)) +
                       arc((3.65,.055), (1.61,-.315), (1.48,.074), (.34,-.03))), INK)
        p.polygon(path(arc((1.02,-.168), (2.17,-.33), (2.38,-.18), (3.48,.004)) +
                       arc((3.48,.004), (2.32,-.23), (2.27,-.38), (1.02,-.168))), INK)
        mark(img, (2220, row+250, 2900, row+309), ID, INK, side)
        mark(img, (636, row+282, 879, row+295), "SOARING LAB", INK, side)
        mark(img, (1712, row+273, 1800, row+294), "JS3", INK, side)
        mark(img, (1812, row+281, 1934, row+294), "RAPTURE", RED, side)
        # Tail graphics. 800 pixels per metre in both directions except Y scale.
        off = 24 + 1024*side
        p.polygon([(off+114,1470),(off+822,1408),(off+896,968),(off+353,968)], INK)
        p.polygon([(off+133,1468),(off+864,1280),(off+933,1435)], WHITE)
        p.polygon([(off+113,1465),(off+884,1295),(off+893,1250)], RED)
        p.polygon([(off+296,995),(off+945,997),(off+945,974),(off+304,974)], RED)
        mark(img, (off+480,1074,off+756,1189), "SL", WHITE, side)
        mark(img, (off+487,1204,off+743,1223), "SOARING LAB", WHITE, side)

    for row in (1536,1792):
        for station in (3,6,7.5):
            x = round(24 + 448 * station)
            p.line((x, row, x, row+220), "#b5bfc5", width=1)
        p.polygon([(3660,row+220),(3932,row),(4080,row),(4080,row+220)], INK)
        p.polygon([(3684,row+220),(3949,row),(3971,row),(3720,row+220)], WHITE)
        p.polygon([(3720,row+220),(3971,row),(4006,row),(3790,row+220)], RED)
        p.polygon([(4000,row+220),(4050,row),(4080,row),(4080,row+220)], RED)
        p.line((24,row+166,3966,row+166), "#7e8b94", width=1)
        for x in (222, 2720):
            p.ellipse((x,row+67,x+21,row+81),outline="#9ba6b1",width=1)
            p.line((x+6,row+74,x+15,row+74),"#83919a",width=1)
            # Recessed filler ring, with the UV origin at the lower left in OBJ8.
            v, u = np.mgrid[-10:11,-14:15]
            r = np.hypot(u/10.5,v/7)
            groove = np.exp(-((r-1)/.15)**2)
            ny, nx = np.gradient(groove)
            nm = np.stack([128+nx*60,128-ny*60,groove*140,221-groove*60],axis=-1)
            normal.paste(Image.fromarray(nm.astype("uint8")),(x-4,row+64))
    mark(img, (944,1826,2330,1939), ID, INK)
    img.save(folder / "exterior.png")
    normal.save(folder / "exterior_NML.png")
    # BLEND_GLASS retains specular highlights without obscuring the pilot's view.
    Image.new("RGBA", (64,64), (91,148,179,29)).save(folder/"exterior_glass.png")
    Image.new("RGBA", (64,64), (128,128,0,242)).save(folder/"exterior_glass_NML.png")
