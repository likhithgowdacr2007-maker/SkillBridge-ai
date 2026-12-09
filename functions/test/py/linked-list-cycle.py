d=open(0).read().split();n=int(d[0]);nx=list(map(int,d[1:1+n]))
s=f=0
def step(x):return -1 if x==-1 else nx[x]
while True:
    f=step(f)
    if f==-1:print('false');break
    f=step(f)
    if f==-1:print('false');break
    s=step(s)
    if s==f:print('true');break
