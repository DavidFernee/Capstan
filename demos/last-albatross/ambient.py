import numpy as np, wave
from scipy.signal import butter,sosfilt,fftconvolve
sr=48000
N=180*sr
rng=np.random.default_rng(840)
mix=np.zeros((N,2))
def add(start,x,pan=0):
 k=round(start*sr);x=x[:N-k]
 mix[k:k+len(x),0]+=x*(1-pan)**.5
 mix[k:k+len(x),1]+=x*(1+pan)**.5
for _ in range(2): rng.standard_normal(96000)
def noise(lo,hi,d):
 x=sosfilt(butter(2,[lo,hi],fs=sr,btype='bandpass',output='sos'),rng.normal(size=int(sr*d)))
 return x/x.std()
for i in range(36):
 t=np.arange(sr*8)/sr
 add(5*i,(noise(80,820,8)+.25*noise(1000,5500,8))*np.sin(np.pi*t/8)**3*(.013 if 11<=i<27 else .006),(-1)**i*.55)
t=np.arange(74*sr)/sr
add(58,noise(1400,7000,74)*.009*np.minimum(1,np.minimum(t,74-t)/5))
for st in [64.6,84.6,115]:
 t=np.arange(6*sr)/sr
 add(st,noise(28,110,6)*.093*np.exp(-.75*t)*(1-np.exp(-12*t)))
for st in [9,23,106,149,154]:
 t=np.arange(2*sr)/sr
 add(st,noise(150,800,2)*.029*np.sin(np.pi*t/2)**6,.26)
mix*=.85/np.abs(mix).max()
mix[-sr*3:]*=np.linspace(1,0,sr*3)[:,None]
mix[:sr]*=np.linspace(0,1,sr)[:,None]
def wav(path,a):
 with wave.open(path,'wb') as w:
  w.setparams((2,2,sr,0,'NONE','NONE'));w.writeframes((a*32767).astype('<i2').tobytes())
wav('ambient.wav',mix)
for i in range(18):wav('part%d.wav'%i,mix[i*sr*10:(i+1)*sr*10])
