from collections import deque
d=open(0).read().split();m=int(d[0]);a=d[1:1+m]
L={};R={};V={}
if m and a[0]!='null':
    V[0]=int(a[0]);q=deque([0]);i=1;c=1
    while q and i<m:
        u=q.popleft()
        for side in (L,R):
            if i<m:
                if a[i]!='null':V[c]=int(a[i]);side[u]=c;q.append(c);c+=1
                i+=1

cur=[0] if V else []
while cur:
    print(*[V[u] for u in cur]);cur=[c for u in cur for c in (L.get(u),R.get(u)) if c is not None]
