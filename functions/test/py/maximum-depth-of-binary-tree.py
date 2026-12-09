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

def dep(u):
    st=[(u,1)];b=0
    while st:
        x,k=st.pop();b=max(b,k)
        for ch in (L.get(x),R.get(x)):
            if ch is not None:st.append((ch,k+1))
    return b
print(dep(0) if V else 0)
