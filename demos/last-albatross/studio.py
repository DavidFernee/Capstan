import ctypes as C,sys,subprocess as sp,os,multiprocessing as mp,time
P,I,S=C.c_void_p,C.c_int,C.c_char_p
def bind(lib,n,r,*args):
 f=getattr(lib,n);f.restype=r;f.argtypes=args;return f
r=C.CDLL('librsvg-2.so.2');c=C.CDLL('libcairo.so.2')
new=bind(r,'rsvg_handle_new_from_data',P,S,C.c_size_t,P)
draw=bind(r,'rsvg_handle_render_cairo',I,P,P)
unref=bind(r,'g_object_unref',None,P)
surface=bind(c,'cairo_image_surface_create_for_data',P,P,I,I,I,I)
ctx=bind(c,'cairo_create',P,P);destroy=bind(c,'cairo_destroy',None,P);free=bind(c,'cairo_surface_destroy',None,P)
def raster(data):
 a=C.create_string_buffer(1280*720*4);s=surface(a,0,1280,720,5120);context=ctx(s);h=new(data,len(data),None)
 if not h:raise ValueError(data[:200])
 assert draw(h,context)
 destroy(context);free(s);unref(h);return a.raw
if __name__=='__main__':
 frames=open('frames','rb').read().strip().split(b'\n')
 print(len(frames),flush=True)
 if len(sys.argv)>1:
  from PIL import Image
  for i in map(int,sys.argv[1:]):
   Image.frombytes('RGB',(1280,720),raster(frames[i]),'raw','BGRX').save(str(i)+'.png')
 else:
  assert len(frames)==2160
  p=sp.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt bgra -s 1280x720 -r 12 -i - -r 24 -c:v libx264 -threads 3 -preset veryfast -crf 15 -pix_fmt yuv420p silent.mp4'.split(),stdin=sp.PIPE)
  with mp.Pool(5) as pool:
   for k in range(0,len(frames),48):
    for a in pool.imap(raster,frames[k:k+48]):p.stdin.write(a)
    print(k,flush=True)
  p.stdin.close();assert p.wait()==0
