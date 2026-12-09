d=open(0).read().split();n=int(d[0]);a=list(map(int,d[1:1+n]));t=int(d[1+n]);s={}
for i,v in enumerate(a):
    if t-v in s: print(s[t-v],i);break
    s[v]=i
