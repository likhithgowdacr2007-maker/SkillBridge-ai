d=open(0).read().split();n=int(d[0]);a=list(map(int,d[1:1+n]));t=int(d[1+n]);l,h=0,n-1;r=-1
while l<=h:
    m=(l+h)//2
    if a[m]==t:r=m;break
    if a[l]<=a[m]:
        if a[l]<=t<a[m]:h=m-1
        else:l=m+1
    else:
        if a[m]<t<=a[h]:l=m+1
        else:h=m-1
print(r)
