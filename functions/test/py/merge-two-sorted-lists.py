d=open(0).read().split();n,m=int(d[0]),int(d[1]);a=list(map(int,d[2:2+n]));b=list(map(int,d[2+n:2+n+m]))
i=j=0;o=[]
while i<n and j<m:
    if a[i]<=b[j]:o.append(a[i]);i+=1
    else:o.append(b[j]);j+=1
o+=a[i:]+b[j:];print(*o)
