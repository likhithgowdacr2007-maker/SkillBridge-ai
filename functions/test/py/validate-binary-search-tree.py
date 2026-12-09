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

ok=True
if V:
    st=[(0,float('-inf'),float('inf'))]
    while st:
        u,lo,hi=st.pop()
        if not lo<V[u]<hi:ok=False;break
        if u in L:st.append((L[u],lo,V[u]))
        if u in R:st.append((R[u],V[u],hi))
print('true' if ok else 'false')
