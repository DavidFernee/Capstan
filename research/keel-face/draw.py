"""Draw one portrait on every processor: draw.py OUT WHO FROM INTO WAY VIEW WIDTH HEIGHT SAMPLES CLEAN"""
import os,subprocess,sys
from PIL import Image
from pathlib import Path
H=Path(__file__).parent;o,*a=sys.argv[1:];w,h=int(a[5]),int(a[6]);n=os.cpu_count() or 1
ps=[subprocess.Popen([H/"build/portrait",*a,str(i),str(n)],stdout=subprocess.PIPE) for i in range(n)]
from concurrent.futures import ThreadPoolExecutor as T
with T(n) as t: d=b"".join(t.map(lambda p:p.communicate()[0],ps))
im=Image.frombytes("RGB",(w,h),d)
im.save(o,quality=93) if o.endswith("jpg") else im.save(o)
