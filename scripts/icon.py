"""Generate Windows, macOS and Linux app icon sources."""
from PIL import Image,ImageDraw
canvas=Image.new('RGBA',(1024,1024))
draw=ImageDraw.Draw(canvas)
draw.rounded_rectangle((16,16,1008,1008),220,'#102338')
for fill,points in (('#f7fbff',[(0,12),(22,16),(46,1),(28,21),(19,22)]),('#ff7144',[(22,25),(55,7),(28,28),(21,31),(13,23)])):
    draw.polygon([((15+x*4.1)*4,(59+y*4.1)*4) for x,y in points],fill)
canvas.save('build/icon.png')
canvas.save('build/icon.ico',sizes=[(n,n) for n in (16,24,32,48,64,128,256)])
