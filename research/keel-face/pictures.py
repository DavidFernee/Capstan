"""Draw every picture in the README, which takes an hour or so on two processors. pictures.py [people] [manner] [feelings] [portraits]"""
import subprocess,sys
from pathlib import Path
from PIL import Image
H=Path(__file__).parent;B=H/"build";want=sys.argv[1:] or ["people","manner","feelings","portraits"]
def draw(out,who,feels,view,w,h,s): subprocess.run([sys.executable,H/"draw.py",str(out),*map(str,(who,0,feels,100,view,w,h,s,100))],check=True)
def sheet(name,across,w,h,s,cells):
    S=Image.new("RGB",(across*w,h*((len(cells)+across-1)//across)))
    for k,(who,feels) in enumerate(cells): draw(B/"cell.png",who,feels,5,w,h,s);S.paste(Image.open(B/"cell.png"),(k%across*w,k//across*h));S.save(B/name)
    S.save(H/name,quality=91)
# Feelings: 0 at rest, 1 happiness, 2 sadness, 3 anger, 4 fear, 5 surprise, 6 disgust, 7 contempt, 8 laughter.
if "people" in want: sheet("people.jpg",4,440,484,14,[(9,0),(3,1),(10,8),(0,0),(6,1),(7,3),(8,1),(5,0),(4,1),(1,7),(11,7),(2,5)])
if "manner" in want: sheet("manner.jpg",4,440,484,12,[(5,1),(7,1),(3,1),(8,1),(5,5),(7,5),(3,5),(8,5)])
if "feelings" in want: sheet("feelings.jpg",4,440,484,12,[(9,k) for k in (0,1,2,3,4,5,6,8)])
if "portraits" in want: draw(H/"woman.jpg",9,1,5,900,990,20);draw(H/"fisherman.jpg",3,1,0,900,990,20)
