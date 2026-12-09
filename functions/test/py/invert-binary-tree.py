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

out=[]
if V:
    q=deque([0])
    while q:
        u=q.popleft()
        if u is None:out.append('null');continue
        out.append(str(V[u]));q.append(R.get(u));q.append(L.get(u))
while out and out[-1]=='null':out.pop()
print(*out)
