import sys;from PIL import Image
o=sys.argv[1];c=int(sys.argv[2]);I=[Image.open(f) for f in sys.argv[3:]];w,h=I[0].size
S=Image.new('RGB',(c*(w+4),((len(I)+c-1)//c)*(h+4)))
for i,m in enumerate(I):S.paste(m,(i%c*(w+4),i//c*(h+4)))
S.save(o)
