from pathlib import Path
import base64,json,subprocess
lines=Path('routes').read_text().splitlines()
assert lines.pop()=='PASS'
pages=[[] for _ in range(16)]
for line in lines:
 *fields,name=line.split('|');p,x,y,w,h,d=map(int,fields)
 pages[p].append([x,y,w,h,d,name])
seen={0}
for _ in pages:seen.update([v[4] for i in list(seen) for v in pages[i]])
assert len(seen)==16
for start,labels,final in [(0,['Video call','Mute','Unmute','End preview','Back to chat'],0),(0,['Send sample','Files','Cancel','Restart preview'],8),(4,['Identity','My devices','Contacts','Settings','Off','On'],13)]:
 for label in labels:start=next(a[4] for a in pages[start] if a[-1]==label)
 assert start==final
print(len(lines),'targets, 16 states and three flows passed')
names=['Emma Harper','Bridge Team','James Ward','Research','Contacts','Call preview','Muted call preview','Call ended','File transfer','Cancelled transfer','Identity','Identity contacts','Devices','Settings','Receipts on','Sample sent']
data=[]
shots=[]
for i in range(16):
 p=Path('raw/Aldis-%d.png'%i)
 buf=subprocess.check_output(['convert',str(p),'-strip','PNG24:-'])
 data.append('data:image/png;base64,'+base64.b64encode(buf).decode())
 if i in [0,4,5,8,10,13]:
  f=Path('Aldis-'+('Conversations' if i==0 else names[i].replace(' ','-'))+'.png');f.write_bytes(buf);shots.append(f)
src=Path('preview.template').read_text().replace('SCREENS',json.dumps(data)).replace('ACTIONS',json.dumps(pages)).replace('TITLES',json.dumps(names))
html=Path('Aldis-Preview.html');html.write_text(src)
