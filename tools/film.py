"""Gameplay film: scripted capture from the running ROM, sound rebuilt from its PSG writes, cut together."""
import subprocess,glob,re,os,numpy as np,wave
from PIL import Image
S=["symbols gen/game.noi","psglog gen/film_psg.txt"];n=[0]
def cap(fr):S.extend(["frames",f"shots shots/f{n[0]:02d}_ {fr//2} 2"]);n[0]+=1
def do(*a):S.extend(a)
def press(k):do(f"hold {k}","run 5","hold none","run 5")
def quit_():
    do("poke demo 0 w1","pause","run 12","hold 1+2","waituntil game_state != 3 60 w1","hold none","run 40")
do("run 20");cap(150);press("1");do("run 12","expect game_state == 1 w1")
cap(80);press("right");do("expect carsel == 1 w1");cap(90);press("right");do("expect carsel == 2 w1");cap(90);press("right");do("expect carsel == 0 w1");cap(60)
press("1");do("run 15","expect game_state == 2 w1");cap(70);press("1");do("run 12","expect trk == 0 w1","poke demo 1 w1");cap(1840);quit_()
do("expect game_state == 1 w1");press("right");do("expect carsel == 1 w1");cap(80);press("1");do("run 15","expect game_state == 2 w1");press("right");do("run 12");cap(70);press("1");do("run 12","expect trk == 1 w1","poke demo 1 w1","run 120");cap(1640);quit_()
do("expect game_state == 1 w1");press("right");do("expect carsel == 2 w1");cap(80);press("1");do("run 15","expect game_state == 2 w1");press("right");do("run 12");press("right");do("run 12");cap(70);press("1");do("run 12","expect trk == 2 w1","poke demo 1 w1","run 120")
cap(1130);do("print meta_fl w1","poke demo 0 w1","hold 1+left");cap(170);do("print pst w1","print pfall w1","hold none","poke demo 1 w1");cap(420)
do("waituntil plap == 2 4000 w1","run 1000");cap(860);do("expect game_state == 4 w1","print frank w1","psgstop","frames")
open('tests/film.txt','w').write('\n'.join(S)+'\n')
for f in glob.glob('shots/f[0-9][0-9]_*.ppm'):os.remove(f)
o=subprocess.run([os.path.expanduser('~/.devkitsms/bin/smstest'),'havoc_helix.sms','tests/film.txt'],capture_output=True,text=True).stdout
print('\n'.join(l for l in o.splitlines() if re.match('print|ok|FAIL|RESULT',l)));assert 'ALL PASSED' in o
st=[int(x) for x in re.findall(r'^frames: (\d+)',o,re.M)];nf=st[-1];st=st[:-1];assert len(st)==n[0]
SR=48000;ev={}
for l in open('gen/film_psg.txt'):f,b=l.split();ev.setdefault(int(f),[]).append(int(b,16))
per=[1]*3;vol=[15]*4;noi=lat=0;ph=[0.]*3;npos=0.;wn=np.random.RandomState(1).choice([-1.,1.],SR);amp=lambda v:0 if v==15 else 10**(-v/10);out=[]
t=np.arange(SR//60)
for f in range(nf+1):
    for b in ev.get(f,[]):
        if b&128:
            lat=b>>4&7;c=lat>>1
            if lat&1:vol[c]=b&15
            elif c<3:per[c]=per[c]&0x3F0|b&15
            else:noi=b&7
        elif not lat&1 and lat<6:per[lat>>1]=per[lat>>1]&15|(b&63)<<4
    s=np.zeros(len(t))
    for c in range(3):
        w=3579545/(32*max(per[c],1))/SR
        if vol[c]<15 and per[c]>5:s+=np.where((ph[c]+t*w)%1<.5,1,-1)*amp(vol[c])
        ph[c]=(ph[c]+len(t)*w)%1
    if vol[3]<15:r=[6991,3496,1748][min(noi&3,2)]/SR;s+=wn[(npos+t*r).astype(int)%SR]*amp(vol[3]);npos+=len(t)*r
    out.append(s)
A=[];ff=subprocess.Popen('ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s 256x192 -r 30 -i - -vf scale=1024:768:flags=neighbor -c:v libx264 -crf 21 -preset fast -pix_fmt yuv420p gen/film_v.mp4',shell=True,stdin=subprocess.PIPE)
tot=0
for i,s in enumerate(st):
    fs=sorted(glob.glob(f'shots/f{i:02d}_*.ppm'));a=np.concatenate(out[s:s+2*len(fs)]);k=np.minimum(np.arange(len(a))/240,1);a=a*k*k[::-1];A.append(a);print(i,'t=%.1f'%(tot/30),len(fs),'len ok',len(a)==len(fs)*1600);tot+=len(fs)
    for f in fs:ff.stdin.write(np.asarray(Image.open(f).convert('RGB')).tobytes())
ff.stdin.close();ff.wait()
a=(np.concatenate(A)*.2*32767).astype('<i2');w=wave.open('gen/film.wav','wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes(a.tobytes());w.close()
subprocess.check_call('ffmpeg -y -loglevel error -i gen/film_v.mp4 -i gen/film.wav -c:v copy -c:a aac -b:a 160k -movflags +faststart havoc_helix_gameplay.mp4',shell=True)
