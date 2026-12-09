from collections import deque
d=open(0).read().split();n,m=int(d[0]),int(d[1]);g=[[] for _ in range(n)];deg=[0]*n
for i in range(m):a,b=int(d[2+2*i]),int(d[3+2*i]);g[b].append(a);deg[a]+=1
q=deque(i for i in range(n) if deg[i]==0);c=0
while q:
    u=q.popleft();c+=1
    for v in g[u]:
        deg[v]-=1
        if deg[v]==0:q.append(v)
print('true' if c==n else 'false')
