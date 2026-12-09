s=open(0).read().split()[0];w=set();l=b=0
for r,c in enumerate(s):
    while c in w:w.remove(s[l]);l+=1
    w.add(c);b=max(b,r-l+1)
print(b)
