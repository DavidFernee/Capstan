import sys,json,subprocess,glob,re,numpy as np,sherpa_onnx
d=glob.glob('/tmp/voice/s/dl/sherpa*')[0]
R=sherpa_onnx.OfflineRecognizer.from_whisper(encoder=glob.glob(d+'/*encoder.int8.onnx')[0],decoder=glob.glob(d+'/*decoder.int8.onnx')[0],tokens=glob.glob(d+'/*tokens.txt')[0],num_threads=2)
B='/home/claude/saddle/build/campaign/'; x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',B+'voices.mp3','-ar','48000','-ac','1','-f','f32le','-'],capture_output=True).stdout,'<f4')
for n,a,l in json.load(open(B+'voices.json')):
    c=x[a:a+l]; p=abs(c).max(); f=np.sqrt((c[:len(c)//960*960].reshape(-1,960)**2).mean(1)); c=np.concatenate([np.zeros(12000),c/p*.7,np.zeros(24000)])[::3].astype('float32'); t=R.create_stream(); t.accept_waveform(16000,c); R.decode_stream(t); print(n[4:],f'{l/48000:.1f}s peak {p:.2f} ends {20*np.log10(f[0]+1e-6):.0f}/{20*np.log10(f[-1]+1e-6):.0f}',t.result.text.strip())
