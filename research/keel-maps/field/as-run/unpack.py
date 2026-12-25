# scenery and animals back out of the packs in use, so that only people change
import json,gzip,base64,re,numpy as np,sys
B='/home/claude/saddle/build/campaign/';who=set('rider my trooper farrier sentry major crowd picket gang hurt keeper porter woman lead medic abed mate advance down server layer loader mg their surrender line aim run charge welsh kiwi digger padre guard staff'.split())
for f,out in dict(riders='mob',depot='camp',town='town',arms='arms',cairo='cairo',gaza='gaza',summer='summer',school='school',jerusalem='jerusalem').items():
    j=json.load(open(B+f+'.json'));z=np.frombuffer(gzip.decompress(base64.b64decode(j['gz'])),np.uint8)
    with open(f'/tmp/bk/{out}.txt','w') as o:
        for n,nv,nt,u,at in j['index']:
            if n.startswith('@'): o.write(json.dumps([n,0,0,1,at])+',\n');continue
            if n.split()[0] in who or n.startswith('cairo officer'): continue
            un=lambda a,b:((lambda q:(q>>1)^-(q&1))(a.astype(np.int32)|b.astype(np.int32)<<8))
            v=np.zeros((nv,12),np.uint8);p=z[at:at+3*nv].reshape(3,nv);h=z[at+3*nv:at+6*nv].reshape(3,nv)
            v[:,:6]=np.cumsum(un(p,h),axis=1).astype('<i2').T.copy().view(np.uint8).reshape(nv,6)
            v[:,6:]=np.cumsum(z[at+6*nv:at+12*nv].reshape(6,nv),axis=1,dtype=np.int64).astype(np.uint8).T
            q=at+12*nv;i=np.cumsum(un(z[q:q+3*nt],z[q+3*nt:q+6*nt])).astype('<u2').tobytes();b=v.tobytes()+i;b+=b'\0'*(-len(b)%3)
            o.write(json.dumps([n,nv,nt,u,base64.b64encode(b).decode()],separators=(',',':'))+',\n')
