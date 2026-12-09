d=open(0).read().split();n,t=int(d[0]),int(d[1]);cs=list(map(int,d[2:2+n]));I=10**9;dp=[0]+[I]*t
for x in range(1,t+1):
    for c in cs:
        if c<=x:dp[x]=min(dp[x],dp[x-c]+1)
print(dp[t] if dp[t]<I else -1)
