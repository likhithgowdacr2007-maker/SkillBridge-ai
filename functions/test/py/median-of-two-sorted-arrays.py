d=open(0).read().split();n,m=int(d[0]),int(d[1]);a=list(map(int,d[2:2+n]));b=list(map(int,d[2+n:2+n+m]))
c=[];i=j=0
while i<n or j<m:
    if j>=m or (i<n and a[i]<=b[j]):c.append(a[i]);i+=1
    else:c.append(b[j]);j+=1
k=len(c);print(float(c[k//2]) if k%2 else (c[k//2-1]+c[k//2])/2)
