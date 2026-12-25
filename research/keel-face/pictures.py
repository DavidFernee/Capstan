"""Draw the pictures in the README, some hours' work on two processors. pictures.py [people] [manner] [feelings] [portraits] [features] [ears] [crowd] [thousand]"""
import os,subprocess,sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image
H=Path(__file__).parent;B=H/"build";want=sys.argv[1:] or ["people","manner","feelings","portraits","features","ears","crowd","thousand"];N=os.cpu_count() or 1
def draw(out,who,feels,view,w,h,s): subprocess.run([sys.executable,H/"draw.py",str(out),*map(str,(who,0,feels,100,view,w,h,s,100))],check=True)
def cell(who,feels,w,h,s,view=5): return Image.frombytes("RGB",(w,h),subprocess.run([B/"portrait",*map(str,(who,0,feels,100,view,w,h,s,100,0,1))],stdout=subprocess.PIPE,check=True).stdout)
def clay(who,w,h,fine=10,view=5): return Image.frombytes("L",(w,h),subprocess.run([B/"look",*map(str,(who,view,0,w,h,fine))],stdout=subprocess.PIPE,check=True).stdout).convert("RGB")
def sheet(name,across,w,h,jobs,one):
    """One face to a processor, so that each is built only once."""
    S=Image.new("RGB",(across*w,h*((len(jobs)+across-1)//across)))
    with ThreadPoolExecutor(N) as t:
        for k,im in enumerate(t.map(lambda j:one(*j),jobs)):
            S.paste(im,(k%across*w,k//across*h))
            if k%across==across-1: S.save(B/name)
    S.save(H/name,quality=90)
faces=lambda name,across,w,h,s,cells: sheet(name,across,w,h,[(a,b,w,h,s) for a,b in cells],cell)
# Feelings: 0 at rest, 1 happiness, 2 sadness, 3 anger, 4 fear, 5 surprise, 6 disgust, 7 contempt, 8 laughter. From 1000 on, whoever lib/folk makes of the number.
if "crowd" in want: sheet("crowd.jpg",16,200,220,[(1000+k,(0,1,0,0,1,0,8,0,1,0,3,0,1,5,0,0,1,2)[k*7%18],200,220,12,7) for k in range(208)],cell)
if "features" in want: sheet("features.jpg",5,300,330,[(10**9+k,300,330,9) for k in range(15)]+[(10**9+k,300,330,9,7) for k in range(115,120)],clay)
if "ears" in want: sheet("ears.jpg",8,200,248,[(k,200,248,9,8) for k in [3]+[k for k in range(1000,1023)]],clay)
if "thousand" in want: sheet("thousand.jpg",40,80,88,[(1000+k,80,88,10,7) for k in range(1000)],clay)
if "people" in want: faces("people.jpg",4,440,484,14,[(9,0),(3,1),(10,8),(0,0),(6,1),(7,3),(8,1),(5,0),(4,1),(1,7),(11,7),(2,5)])
if "manner" in want: faces("manner.jpg",4,440,484,12,[(5,1),(7,1),(3,1),(8,1),(5,5),(7,5),(3,5),(8,5)])
if "feelings" in want: faces("feelings.jpg",4,440,484,12,[(9,k) for k in (0,1,2,3,4,5,6,8)])
if "portraits" in want: draw(H/"woman.jpg",1435,1,5,900,990,24);draw(H/"fisherman.jpg",3,1,0,900,990,24)
