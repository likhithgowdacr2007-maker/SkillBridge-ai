d=open(0).read().split();a=list(map(int,d[1:]));m=a[0];b=0
for x in a:
    m=min(m,x);b=max(b,x-m)
print(b)
