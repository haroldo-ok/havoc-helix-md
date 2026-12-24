import re,sys
cyc={}
for l in open('/tmp/d.txt'):
    m=re.match(r'^([0-9A-F]{6})\s+(\d+)\s',l)
    if m:cyc[int(m.group(1),16)]=int(m.group(2))
cur='';acc={}
for l in open('gen/main.rst'):
    m=re.search(r';src/main.c:(\d+): (.*)',l)
    if m:cur=m.group(1)+' '+m.group(2).strip()[:110];continue
    m=re.match(r'^\s*([0-9A-F]{6,8})\s',l)
    if m and int(m.group(1),16) in cyc:acc[cur]=acc.get(cur,0)+cyc.pop(int(m.group(1),16))
for k,v in sorted(acc.items(),key=lambda x:-x[1])[:14]:print(v//int(sys.argv[1]),k)
