d=open(0).read().split();n=int(d[0]);a=list(map(int,d[1:1+n]));t=int(d[1+n]);l,h=0,n-1;r=-1
while l<=h:
    m=(l+h)//2
    if a[m]==t:r=m;break
    if a[m]<t:l=m+1
    else:h=m-1
print(r)
