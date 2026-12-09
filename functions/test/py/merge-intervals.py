d=open(0).read().split();n=int(d[0]);iv=sorted((int(d[1+2*i]),int(d[2+2*i])) for i in range(n));o=[list(iv[0])]
for s,e in iv[1:]:
    if s<=o[-1][1]:o[-1][1]=max(o[-1][1],e)
    else:o.append([s,e])
for s,e in o:print(s,e)
