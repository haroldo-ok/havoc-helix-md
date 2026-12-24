"""Compare VRAM dumped from the running ROM with the ideal 3D render of the position on screen."""
import numpy as np
for t in range(3):
    b=open(f'gen/dump{t}.bin','rb').read();v=np.frombuffer(b[:16384],np.uint8);ram=b[-8192:]
    sym={l.split()[1]:int(l.split()[2],16) for l in open('gen/game.noi') if l.startswith('DEF')}
    sp=int.from_bytes(ram[sym['_sp']-0xC000:][:2],'little');fr=np.load(f'gen/f{t}.npy');N=len(fr)
    pl=np.unpackbits(v.reshape(-1,8,4),axis=2).reshape(-1,8,4,8);px=(pl*np.array([1,2,4,8])[None,None,:,None]).sum(2)
    nt=v[0x3800:0x3F00].view('<u2').reshape(28,32)[3:21]&511
    im=px[nt].swapaxes(1,2).reshape(144,256);e=[(im!=fr[(sp+k)%N]).mean()*100 for k in(-1,0,1)]
    print(f'circuit {t}: position {sp}/{N}  pixel error vs ideal render {e[1]:.2f}%  (previous {e[0]:.1f}%, next {e[2]:.1f}%)')
