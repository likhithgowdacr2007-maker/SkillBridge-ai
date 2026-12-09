d=open(0).read().split();a=list(map(int,d[1:]));n=len(a);l=[1]*n;r=[1]*n
for i in range(1,n):l[i]=l[i-1]*a[i-1]
for i in range(n-2,-1,-1):r[i]=r[i+1]*a[i+1]
print(*[l[i]*r[i] for i in range(n)])
