# Reads the measured and modelled curves out of the lines drawn in NIST TN 1889v3 (appendix C) and writes them as points.
#   python3 -I read_curves.py NIST.TN.1889v3.pdf curves.json
import sys
import pdfplumber,json,re
pdf=pdfplumber.open(sys.argv[1])
pages=[157,158,159,160,161,169,186,190,191,192,196,197,198,199,303,317,319,320]
out=[]
def num(s):
    try: return float(s)
    except: return None
for pn in pages:
    p=pdf.pages[pn-1]; H=p.height
    words=p.extract_words(keep_blank_chars=False,extra_attrs=[])
    # axes: 3-point thin curves; collect unique bboxes
    boxes=[]
    for c in p.curves:
        if len(c['pts'])==3 and c['linewidth']<0.3:
            xs=[q[0] for q in c['pts']]; ys=[q[1] for q in c['pts']]
            b=(min(xs),min(ys),max(xs),max(ys))
            if b[2]-b[0]>150 and not any(abs(b[0]-a[0])<2 and abs(b[1]-a[1])<2 for a in boxes): boxes.append(b)
    for b in boxes:
        inside=[w for w in words if b[0]-1<w['x0'] and w['x1']<b[2]+30 and b[1]<w['top']<b[1]+22]
        title=' '.join(w['text'] for w in sorted(inside,key=lambda w:(round(w['top']/4),w['x0'])))
        xt=[(num(w['text']),(w['x0']+w['x1'])/2) for w in words if b[3]<w['top']<b[3]+9 and b[0]-8<w['x0']<b[2]+8 and num(w['text']) is not None]
        yt=[(num(w['text']),(w['top']+w['bottom'])/2) for w in words if b[0]-30<w['x0'] and w['x1']<b[0]+1 and b[1]-6<(w['top']+w['bottom'])/2<b[3]+6 and num(w['text']) is not None]
        if len(xt)<2 or len(yt)<2: print('noticks',pn,b,title); continue
        xmax=max(v for v,_ in xt); ymax=max(v for v,_ in yt)
        X=lambda x:(x-b[0])/(b[2]-b[0])*xmax
        Y=lambda y:(b[3]-y)/(b[3]-b[1])*ymax
        ser={}
        for c in p.curves+p.lines:
            if c['linewidth']<4: 
                continue
            pts=c["pts"]
            if len(pts)<=2 and abs(pts[0][1]-pts[-1][1])<1e-6: continue
            if not all(b[0]-2<=x<=b[2]+2 and b[1]-2<=y<=b[3]+2 for x,y in pts): continue
            d=c.get('dash'); dashed=bool(d and d[0])
            col=c['stroking_color']; col=tuple(col) if isinstance(col,(list,tuple)) else (col,)
            key=('dash' if dashed else 'solid')+str(col)
            ser.setdefault(key,[]).extend((round(X(x),3),round(Y(y),2)) for x,y in pts)
        for k in ser: ser[k]=sorted(set(ser[k]))
        out.append(dict(page=pn,title=title,xmax=xmax,ymax=ymax,ser=ser))
        print(pn,title[:60],xmax,ymax,{k:len(v) for k,v in ser.items()})
json.dump(out,open(sys.argv[2],'w'))
