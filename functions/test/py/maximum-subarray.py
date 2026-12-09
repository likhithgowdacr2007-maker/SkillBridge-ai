d=open(0).read().split();a=list(map(int,d[1:]));c=b=a[0]
for x in a[1:]:
    c=max(x,c+x);b=max(b,c)
print(b)
