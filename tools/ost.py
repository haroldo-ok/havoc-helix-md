"""Soundtrack audio, synthesised from the same register frames the ROM plays."""
import sys,wave,subprocess,numpy as np
sys.path.insert(0,'tools');import music
SR=48000;NF=SR//60;t=np.arange(NF);amp=lambda v:0 if v==15 else 10**(-v/10);out=[];pos=0
lfsr=0x8000;w=[]
for _ in range(SR):w.append(1. if lfsr&1 else -1.);lfsr=(lfsr>>1)|(((lfsr^(lfsr>>3))&1)<<15)
w=np.array(w)
for name in('rust','neon','ice','title'):
    fr,loop=music.render(name);ph=[0.]*3;npos=0.;r=0;s_=[]
    for x in fr:
        s=np.zeros(NF)
        for c in range(3):
            i=3579545/32/x[c*2]/SR
            if x[c*2+1]<15:
                for o in range(4):s+=np.where((ph[c]+(t+o/4)*i)%1<.5,.25,-.25)*amp(x[c*2+1])
            ph[c]=(ph[c]+NF*i)%1
        if x[6] is not None:r=[6991,3496,1748][x[6]&3]/SR
        if x[7]<15:s+=w[(npos+t*r).astype(int)%SR]*amp(x[7])
        npos+=NF*r;s_.append(s)
    a=np.concatenate(s_);a-=np.convolve(a,np.ones(961)/961,'same');rms=np.sqrt((a**2).mean());act=[100*np.mean([x[c*2+1]<13 for x in fr]) for c in range(3)]
    print(name,'starts %.1fs len %.1fs rms %.3f peak %.2f'%(pos/SR,len(a)/SR,rms,abs(a).max()),'voice activity % bass/lead/harmony',[round(v) for v in act])
    e=np.ones(len(a));e[-SR*2:]=np.linspace(1,0,SR*2);a=np.r_[a*e,np.zeros(SR//2)];pos+=len(a);out.append(a)
a=np.concatenate(out);a=(a/abs(a).max()*.85*32767).astype('<i2')
f=wave.open('gen/ost.wav','wb');f.setnchannels(1);f.setsampwidth(2);f.setframerate(SR);f.writeframes(a.tobytes());f.close()
subprocess.check_call('ffmpeg -y -loglevel error -i gen/ost.wav -b:a 192k havoc_helix_soundtrack.mp3',shell=True)
