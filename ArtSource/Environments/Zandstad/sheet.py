"""Put the pictures of studio.py on one sheet. Run: python sheet.py OUT (needs Pillow and matplotlib)."""
import sys, json
from PIL import Image, ImageDraw, ImageFont
import matplotlib
F=lambda s:ImageFont.truetype(matplotlib.get_data_path()+"/fonts/ttf/DejaVuSans-Bold.ttf",s)
o=sys.argv[1]; info=json.load(open(o+"/zandstad.json"))["assets"]; names=[]
for k in info:
    n=k[9:]; n="HuisOpen" if n.startswith("HuisOpen") else n
    if n not in names: names.append(n)
W=475; rows=-(-len(names)//4); a,b=(Image.open(f"{o}/{x}.jpg").resize((955,537)) for x in ("plein","plein-hoog"))
s=Image.new("RGB",(1920,547+rows*400),"white"); s.paste(a,(0,0)); s.paste(b,(965,0)); d=ImageDraw.Draw(s)
for i,n in enumerate(names):
    x,y=(i%4)*482,547+(i//4)*400; s.paste(Image.open(f"{o}/kaart-{n}.jpg").resize((W,356)),(x,y)); d.text((x+6,y+361),"Zandstad_"+n,font=F(21),fill="#222")
s.save(o+"/Overzicht.jpg",quality=88)
