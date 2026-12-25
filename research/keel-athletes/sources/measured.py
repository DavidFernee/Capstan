# Works out the numbers in lib/measured.cap from the public files of ANSUR II. Not needed to build or run anything.
#   python3 -I measured.py ANSUR_II_MALE_Public.csv ANSUR_II_FEMALE_Public.csv
import sys, numpy as np, pandas as pd
from scipy.optimize import nnls
LONG = [('LEGS','trochanterionheight'),('KNEES','lateralfemoralepicondyleheight'),('SHOULDERS','biacromialbreadth'),('HIPS','bicristalbreadth'),
        ('UPPER_ARM','acromionradialelength'),('FOREARM','radialestylionlength'),('HAND','handlength'),('FOOT','footlength'),('SKULL','tragiontopofhead')]
ROUND = [('NECK_','neckcircumference'),('CHEST_','chestcircumference'),('WAIST_','waistcircumference'),('SEAT_','buttockcircumference'),('THIGH_','thighcircumference'),
         ('CALF_','calfcircumference'),('ARM_','bicepscircumferenceflexed'),('FORE_','forearmcircumferenceflexed'),
         ('KNEE_','lowerthighcircumference'),('ANKLE_','anklecircumference'),('WRIST_','wristcircumference'),
         ('CHEST_WIDE','chestbreadth'),('CHEST_DEEP','chestdepth'),('WAIST_WIDE','waistbreadth'),('WAIST_DEEP','waistdepth'),('SEAT_WIDE','hipbreadth'),('SEAT_DEEP','buttockdepth'),('SHOULDERS_WIDE','bideltoidbreadth')]
PLACES = [('chestheight','CHEST_AT'),('waistheightomphalion','WAIST_AT'),('buttockheight','SEAT_AT'),('crotchheight','CROTCH_AT'),('cervicaleheight','NAPE_AT'),('acromialheight','POINT_AT')]
KNOBS = 17                                        # the nine lengths, and the first eight girths
def load(path, woman):
    d = pd.read_csv(path, encoding='latin1'); d = d[d.Age >= 18].copy()
    inch = lambda c: d[c]/25.4
    # Body fat by the US Navy's tape (Hodgdon and Beckett 1984). A woman's is taped at the narrowest waist and ANSUR's at the navel, so hers is lowered by 4.5.
    if woman: fat = 163.205*np.log10(inch('waistcircumference')+inch('buttockcircumference')-inch('neckcircumference'))-97.684*np.log10(d.stature/25.4)-78.387-4.5
    else: fat = 86.010*np.log10(inch('waistcircumference')-inch('neckcircumference'))-70.041*np.log10(d.stature/25.4)+36.76
    fat = fat.clip(10 if woman else 4, 60); d = d.assign(kg=d.weightkg/10, m=d.stature/1000, pct=fat)
    return d.assign(F=d.kg*d.pct/100, M=d.kg*(1-d.pct/100))
for path, woman in ((sys.argv[1], False), (sys.argv[2], True)):
    s = 'WOMAN' if woman else 'MAN'; d = load(path, woman); H, M, F, age = d.m.values, d.M.values, d.F.values, (d.Age.values-30)/10; Z = []
    print(f'// {s}: {len(d)} people'); one=np.ones(len(H)); out=[]
    for n, c in LONG:
        X = np.c_[one, np.log(H/1.7)]; y=np.log(d[c].values); b = np.linalg.lstsq(X, y, rcond=None)[0]; r = y-X@b; out += [round(np.exp(b[0])*10), round(b[1]*1000), round(r.std()*1e4)]; Z.append(r/r.std())
    print('LONG', out); out=[]
    for i,(n, c) in enumerate(ROUND):
        y = d[c].values/1000; g=0
        for _ in range(6):
            yy=y/np.exp(g*age); A = np.c_[M/H, F/H, 10*H*H]/1000; k = nnls(A/yy[:,None]**2, one)[0]; r=np.log(y/np.sqrt(A@k)); g=np.linalg.lstsq(np.c_[one,age],r,rcond=None)[0][1]
        r=np.log(y/np.sqrt(A@k))-g*age; k=k*np.exp(2*r.mean()); r-=r.mean()
        out += [round(k[0]*100), round(k[1]*100), round(k[2]*100), round(g*1e4), round(r.std()*1e4)]
        if i < 8: Z.append(r/r.std())
    print('ROUND', out)
    out=[]
    for c,n in PLACES:
        b=np.linalg.lstsq(np.c_[one,np.log(H/1.7)],np.log(d[c].values),rcond=None)[0]; out+= [round(np.exp(b[0])*10),round(b[1]*1000)]
    print('PLACES', out)
    Z = np.clip(np.array(Z),-9,9); R = np.corrcoef(Z); D = np.einsum('ij,ij->j', Z, np.linalg.solve(R, Z))
    print('ODDS lower triangle', [round(R[i,j]*1000) for i in range(KNOBS) for j in range(i)])
    print('D2 quantiles .5 .99 .999 max', np.quantile(D,[.5,.99,.999,1]).round(1), 'max |z| per', np.abs(Z).max(1).round(1), 'eig', np.linalg.eigvalsh(R)[:3].round(3))
    bmi=d.kg/d.m**2
    X=np.c_[one,bmi-25,(bmi-25)**2,age];b=np.linalg.lstsq(X,d.pct.values,rcond=None)[0];print('fat by bmi',b.round(4),'sd',(d.pct-X@b).std().round(2))
    ff=d.M/d.m**2; fm=d.F/d.m**2; print('ffmi mean sd',ff.mean().round(2),ff.std().round(2),'range',ff.min().round(1),ff.max().round(1),'fmi',fm.min().round(1),fm.max().round(1),'bmi',bmi.min().round(1),bmi.max().round(1),'H',d.stature.min(),d.stature.max())
    q=(ff-(29 if not woman else 23)-.35*fm); print('over cap',(q>0).sum())
