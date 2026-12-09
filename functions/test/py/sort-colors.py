d=open(0).read().split();a=list(map(int,d[1:]));l=0;m=0;h=len(a)-1
while m<=h:
    if a[m]==0:a[l],a[m]=a[m],a[l];l+=1;m+=1
    elif a[m]==1:m+=1
    else:a[m],a[h]=a[h],a[m];h-=1
print(*a)
