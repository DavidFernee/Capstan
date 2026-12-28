# Makes the page's samples, all invented: a harbour drawn here, a small animation of it, a short tune of sines, and a film of both.
# Then writes assets.js (the decoders and the samples, as text) beside a copy of index.html in build/halyard-page.
# Run build.sh first. Needs numpy, Pillow, soundfile and ffmpeg, which only make the samples.
import base64, json, os, shutil
import numpy as np
from PIL import Image, ImageDraw
S=2
def harbour(w,h,flags=True,at=0.,ship=0.,bob=0.):
    W,H=w*S,h*S
    y=np.linspace(0,1,H)[:,None];x=np.linspace(0,1,W)[None,:]
    a=np.zeros((H,W,3))
    top,mid=np.array([38,70,130.]),np.array([250,196,140.])
    t=np.clip(y/.58,0,1)**1.4
    sky=top*(1-t)[...,None]+mid*t[...,None]
    sun=np.exp(-(((x-.70)*W/H)**2+(y-.47)**2)/.012)[...,None]
    a[:]=sky+sun*np.array([60,70,60.])
    sea=np.array([30,74,110.])*(1-(y-.58)/.42)[...,None]*1.0+np.array([10,34,60.])
    rip=(np.sin(y**2*260-at*3+np.sin(x*24+y*50+at)*1.8)>.55)*np.clip(1-abs(x-.70)*(3-y*1.5),0,1)
    sea=sea+rip[...,None]*np.array([190,130,70.])
    a=np.where((y>.58)[...,None],sea,a)
    im=Image.fromarray(np.clip(a,0,255).astype('uint8'));d=ImageDraw.Draw(im)
    P=lambda px,py:(px*W,py*H)
    d.polygon([P(0,.58),P(0,.50),P(.10,.47),P(.2,.52),P(.33,.505),P(.5,.565),P(.62,.58)],fill=(58,72,112))
    d.polygon([P(.8,.58),P(.88,.54),P(1,.52),P(1,.58)],fill=(84,86,122))
    # a schooner, which may have sailed on
    P=lambda px,py:((px+ship)*W,(py+bob)*H)
    d.polygon([P(.17,.70),P(.60,.70),P(.65,.655),P(.56,.79),P(.23,.79)],fill=(24,28,44))
    d.line([P(.18,.713),P(.62,.703)],fill=(236,226,204),width=int(.006*H))
    d.line([P(.62,.68),P(.76,.60)],fill=(24,28,44),width=int(.008*H))
    for mx,ht in((.31,.13),(.48,.08)): d.line([P(mx,.70),P(mx,ht)],fill=(40,30,30),width=int(.010*H))
    def sail(p,c,s):
        d.polygon([P(*q) for q in p],fill=c); 
        d.polygon([P(*p[0]),P(*p[1]),P(p[1][0]*.6+p[2][0]*.4,p[1][1]*.6+p[2][1]*.4)],fill=s)
    sail([(.305,.24),(.305,.66),(.18,.66),(.215,.30)],(240,226,200),(214,190,164))
    sail([(.475,.20),(.475,.66),(.325,.66),(.375,.26)],(246,232,206),(220,196,168))
    sail([(.49,.15),(.49,.63),(.74,.61)],(250,238,214),(226,204,176))
    if flags:
        # a hoist of signal flags: H, A, L, Y
        d.line([P(.48,.085),P(.86,.40)],fill=(60,50,50),width=max(1,int(.003*H)))
        R,B,Yl,Wh,K=(206,38,44),(24,72,168),(250,206,40),(250,250,246),(24,24,28)
        for i,f in enumerate("HALY"):
            u=.16+i*.18;cx=.48+(.86-.48)*u;cy=.085+(.40-.085)*u
            x0,y0=P(cx,cy);s=.075*H;w1=s*1.2
            r=lambda a,b,c,e,col:d.rectangle([x0+a*w1,y0+b*s,x0+c*w1,y0+e*s],fill=col)
            if f=="H": r(0,0,.5,1,Wh);r(.5,0,1,1,R)
            if f=="A": r(0,0,.45,1,Wh);d.polygon([(x0+.45*w1,y0),(x0+w1,y0),(x0+.75*w1,y0+.5*s),(x0+w1,y0+s),(x0+.45*w1,y0+s)],fill=B)
            if f=="L": r(0,0,1,1,Yl);r(.5,0,1,.5,K);r(0,.5,.5,1,K)
            if f=="Y":
                r(0,0,1,1,Yl)
                for k in range(-5,6,2):
                    pts=[(k/5,1),((k+1)/5,1),((k+1)/5+1,0),(k/5+1,0)]
                    q=Image.new('L',(int(w1)+1,int(s)+1),0);ImageDraw.Draw(q).polygon([(p*w1,v*s) for p,v in pts],fill=255)
                    im.paste(R,(int(x0),int(y0)),q)
                d=ImageDraw.Draw(im)
    d.polygon([P(.23,.79),P(.56,.79),P(.52,.84),P(.28,.84)],fill=(16,38,60))
    return im.resize((w,h),Image.LANCZOS)
here=os.path.dirname(os.path.abspath(__file__));root=os.path.join(here,'../../..');o=os.path.join(root,'build/halyard-page/');os.makedirs(o,exist_ok=True)
harbour(1200,800).save(o+'s.png')
harbour(1600,1067).save(o+'s.jpg',quality=88,progressive=True)
fr=[]
for k in range(4):
    g=harbour(480,320,k%2==0);fr.append(g.quantize(128))
fr[0].save(o+'s.gif',save_all=True,append_images=fr[1:],duration=400,loop=0)
import soundfile as sf
R=44100;T=9.0;t=np.arange(int(R*T))/R;L=np.zeros_like(t);Q=np.zeros_like(t)
def note(at,f,dur,pan,g=.16):
    s=int(at*R);n=min(len(t)-s,int(dur*R));u=np.arange(n)/R
    w=sum(np.sin(2*np.pi*f*k*u)*(.5**(k-1)) for k in(1,2,3,4))*np.minimum(u/.012,1)*np.exp(-u*2.2)*g
    w*=np.clip((dur-u)/.05,0,1);L[s:s+n]+=w*(1-pan);Q[s:s+n]+=w*pan
hz=lambda m:440*2**((m-69)/12)
tune=[62,66,69,74,73,69,71,67,66,69,64,66,62]
for i,m in enumerate(tune): note(.1+i*.55,hz(m),2.2 if i==12 else 1.2,.35+.3*(i%2))
for i,m in enumerate([50,55,50,57,55,45,50]): note(.1+i*1.1,hz(m),1.9,.5,.2)
x=np.stack([L,Q],1);x=x/abs(x).max()*.8
sf.write(o+'s.flac',(x*32767).astype('int16'),R,subtype='PCM_16',format='FLAC',compression_level=.8)
# The film: the schooner sails across, in 9 seconds, with the tune. ffmpeg only makes the sample.
import subprocess
FW,FH,FPS=1280,720,24
sf.write(o+'s.wav',(x*32767).astype('int16'),R,subtype='PCM_16')
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{FW}x{FH}','-r',str(FPS),'-i','-','-i',o+'s.wav','-pix_fmt','yuv420p','-c:v','libvpx-vp9','-b:v','1200k','-g','48','-c:a','libopus','-b:a','64k','-cues_to_front','1','-fflags','+bitexact','-map_metadata','-1',o+'s.webm'],stdin=subprocess.PIPE)
for k in range(int(T*FPS)):
    u=k/FPS;p.stdin.write(harbour(FW,FH,True,u,-.62+u*.105,.006*np.sin(u*2.1)).tobytes())
p.stdin.close();assert p.wait()==0;os.remove(o+'s.wav')
# The same film at half the width and height, for a machine that cannot keep up. Its sound is the same, byte for byte.
subprocess.run(['ffmpeg','-v','error','-y','-i',o+'s.webm','-vf',f'scale={FW//2}:{FH//2}:flags=area','-c:v','libvpx-vp9','-b:v','400k','-g','48','-c:a','copy','-cues_to_front','1','-fflags','+bitexact','-map_metadata','-1',o+'s.small'+'.webm'],check=True)
# And the same film once more with its pictures as AV1, in both sizes. Its sound is in a file of its own, which serves both.
for a,b in(('webm','new.webm'),('small.webm','newsmall.webm')):
    subprocess.run(['ffmpeg','-v','error','-y','-i',o+'s.'+a,'-c:v','libaom-av1','-pix_fmt','yuv420p','-cpu-used','6','-row-mt','1','-crf','34','-b:v','0','-g','48','-an','-cues_to_front','1','-fflags','+bitexact','-map_metadata','-1',o+'s.'+b],check=True)
subprocess.run(['ffmpeg','-v','error','-y','-i',o+'s.webm','-vn','-c:a','copy','-cues_to_front','1','-fflags','+bitexact','-map_metadata','-1',o+'s.tune.webm'],check=True)
f={k:open(o+'s.'+k,'rb').read() for k in('png','jpg','gif','flac','webm')}
f['small']=open(o+'s.small.webm','rb').read()
f['av1']=open(o+'s.new.webm','rb').read()
f['av1small']=open(o+'s.newsmall.webm','rb').read()
f['tune']=open(o+'s.tune.webm','rb').read()
f['wasm']=open(os.path.join(root,'build/halyard-viewer.wasm'),'rb').read()
open(o+'assets.js','w').write('const HALYARD='+json.dumps({k:base64.b64encode(v).decode() for k,v in f.items()})+';\n')
shutil.copy(os.path.join(here,'index.html'),o)
for k in('png','jpg','gif','flac','webm','small.webm','new.webm','newsmall.webm','tune.webm'): os.remove(o+'s.'+k)
