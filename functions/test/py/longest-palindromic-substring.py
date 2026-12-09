s=open(0).read().split()[0];n=len(s);b=0
def ex(l,r):
    while l>=0 and r<n and s[l]==s[r]:l-=1;r+=1
    return r-l-1
for i in range(n):b=max(b,ex(i,i),ex(i,i+1))
print(b)
