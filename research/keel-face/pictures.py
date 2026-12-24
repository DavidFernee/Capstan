"""Draw every picture in the README and the film, which takes an hour or so on two processors. pictures.py [portraits] [sheet] [film]"""
import subprocess,sys
from pathlib import Path
from PIL import Image
H=Path(__file__).parent;B=H/"build";(B/"film").mkdir(exist_ok=True);want=sys.argv[1:] or ["portraits","sheet","film"]
def draw(out,who,a,b,way,view,w,h,s): subprocess.run([sys.executable,H/"draw.py",str(out),*map(str,(who,a,b,way,view,w,h,s,100))],check=True)
if "portraits" in want:
    draw(H/"happiness.jpg",0,0,1,100,0,960,1060,48);draw(H/"another.jpg",1,0,1,60,5,960,1060,48)
if "sheet" in want:
    S=Image.new("RGB",(2160,1240))
    for k in range(8): draw(B/f"s{k}.png",0,0,k,100,5,540,620,30);S.paste(Image.open(B/f"s{k}.png"),(k%4*540,k//4*620));S.save(H/"feelings.jpg",quality=91)
if "film" in want:
    way=[0,1,5,4,2,3,6,7,0];n=0;rows=[]
    for a,b in zip(way,way[1:]):
        for f in (12,38,68,90,100): draw(B/f"film/{a}-{b}-{f}.png",0,a,b,f,5,480,552,10);rows+=[f"file '{a}-{b}-{f}.png'\nduration {0.9 if f==100 else 0.07}"]
    (B/"film/list.txt").write_text("\n".join(rows)+"\n"+rows[-1].split("\n")[0]+"\n")
    subprocess.run(["ffmpeg","-y","-loglevel","error","-f","concat","-i",B/"film/list.txt","-vf","minterpolate=fps=30:mi_mode=blend,format=yuv420p","-c:v","libx264","-crf","17","-movflags","+faststart",B/"feelings.mp4"],check=True)
