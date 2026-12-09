d=open(0).read().split();a=list(map(int,d[1:]));dp=[1]*len(a)
for i in range(len(a)):
    for j in range(i):
        if a[j]<a[i]:dp[i]=max(dp[i],dp[j]+1)
print(max(dp))
