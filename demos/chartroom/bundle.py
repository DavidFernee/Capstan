from prepare import charts
from pathlib import Path
import base64,json,re
data=[]
for line in Path('Chartroom.cap').read_text().splitlines():
 if 'if(!load_sheet' not in line:continue
 name,title,who,credit,focus=re.findall('"([^"]+)"',line)
 name=name[:-4]
 u,v=map(int,re.search(r',(\d+),(\d+)\)\)',line).groups())
 w,h={'Flinders':(4716,3320),'River':(4127,3348),'Cook':(1093,1508),'Tasman':(1400,1081)}[name]
 url='https://commons.wikimedia.org/wiki/File:'+charts[name][0].split('/')[-1]
 jpg=Path(('RiverView' if name=='River' else name)+'.jpg').read_bytes()
 data.append(dict(title=title,by=who,credit=credit,focus=focus,u=u/1000,v=v/1000,w=w,h=h,url=url,img='data:image/jpeg;base64,'+base64.b64encode(jpg).decode()))
assert len(data)==4
Path('Chartroom.html').write_text(Path('viewer.template').read_text().replace('DATASET',json.dumps(data)))
