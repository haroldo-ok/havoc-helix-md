"""Prove the ROM plays the composed score: park the car, log the chip for longer than the song, compare each frame."""
import subprocess,os,sys
sys.path.insert(0,'tools');import music
for t,name in enumerate(('rust','neon','ice')):
    s=f"symbols gen/game.noi\nrun 90\nhold 1\nrun 5\nhold none\nrun 60\nhold 1\nrun 5\nhold none\nrun 60\n"+"hold right\nrun 6\nhold none\nrun 30\n"*t+"psglog gen/chk.txt\nhold 1\nrun 5\nhold none\nrun 60\nexpect game_state == 3 w1\nrun 4300\npsgstop\n"
    open('gen/chk_in.txt','w').write(s);o=subprocess.run([os.path.expanduser('~/.devkitsms/bin/smstest'),'havoc_helix.sms','gen/chk_in.txt'],capture_output=True,text=True).stdout;assert 'ALL PASSED' in o,o
    ev={}
    for l in open('gen/chk.txt'):f,b=l.split();ev.setdefault(int(f),[]).append(int(b,16))
    P=[0]*3;V=[15]*4;lat=0;st=[]
    for f in range(min(ev),max(ev)+1):
        for b in ev.get(f,[]):
            if b&128:
                lat=b>>4&7;c=lat>>1
                if lat&1:V[c]=b&15
                elif c<3:P[c]=P[c]&0x3f0|b&15
            elif not lat&1 and lat<6:P[lat>>1]=P[lat>>1]&15|(b&63)<<4
        st.append((tuple(P),tuple(V)))
    fr,loop=music.render(name);n=len(fr);ix=lambda k:k if k<n else loop+(k-loop)%(n-loop)
    def bad(off,rng):return sum(any(st[f][1][c]!=x[c*2+1] or (x[c*2+1]<15 and st[f][0][c]!=x[c*2]) for c in range(3)) or st[f][1][3]!=x[7] for f in rng for x in [fr[ix(f-off)]])
    off=min(range(0,200),key=lambda o:bad(o,range(1000,1400)))
    print(name,'offset',off,'frames compared',len(st)-900-5,'mismatching',bad(off,range(900,len(st)-5)),'(song',n,'frames, so the loop is covered:',len(st)-off>n,')')
