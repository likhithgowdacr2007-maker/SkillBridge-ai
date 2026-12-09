d=open(0).read().split();n=int(d[0]);v=d[1:1+n]
class N:
    def __init__(s,x):s.x=x;s.n=None
h=None
for x in reversed(v):
    z=N(x);z.n=h;h=z
p=None
while h:nx=h.n;h.n=p;p=h;h=nx
o=[]
while p:o.append(p.x);p=p.n
print(*o)
