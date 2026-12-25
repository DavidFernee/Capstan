from PIL import Image,ImageDraw,ImageFont
import glob,sys
O=sys.argv[1]                                  # writes cap0.png to cap8.png and end.png there
def f(n,b=False):
    c=[p for p in glob.glob('/usr/share/fonts/**/*.ttf',recursive=True) if ('DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf') in p]+glob.glob('/usr/share/fonts/**/*Sans*Regular*.ttf',recursive=True)
    return ImageFont.truetype(c[0],n)
c=[("Flinders Street","Swanston Street corner, opened 1910"),("Under the clocks","Nine dials over the entrance"),("The clock tower","Four dials, each 3.35 m across"),("X'Trapolis 100","Arriving on a summer evening"),("X'Trapolis 100","71.68 m long, 3.046 m wide, as published"),("Clear glass","Every window is an opening with a carriage behind it"),("The saloon","216 seats in each three-carriage set"),("Town Hall","High Capacity Metro Train. The hall is a type, not a survey"),("Yarraville","Siemens Nexas. The station is a type, not a survey"),("","")]
for i,(a,b) in enumerate(c):
    m=Image.new('RGBA',(1280,720),(0,0,0,0));d=ImageDraw.Draw(m)
    if a:
        g=Image.new('L',(1,720),0)
        for y in range(560,720): g.putpixel((0,y),int((y-560)*150/160))
        m.paste((0,0,0,255),(0,0),g.resize((1280,720)));d.text((56,622),a,font=f(32,True),fill=(255,255,255,255));d.text((56,664),b,font=f(19),fill=(235,235,235,255))
    m.save(f'{O}/cap{i}.png')
m=Image.new('RGBA',(1280,720),(0,0,0,150));d=ImageDraw.Draw(m)
for y,t,s,b in((262,"Melbourne's metropolitan railway",46,True),(336,"5 types of train, 227 stations, drawn and lit in Capstan with Keel",22,False),(398,"Flinders Street and the X'Trapolis 100 follow photographs. The other stations are types.",17,False),(426,"An independent study. Not made or approved by any operator or government.",17,False)): d.text((640,y),t,font=f(s,b),fill=(255,255,255,255),anchor='mm')
m.save(f'{O}/end.png')
