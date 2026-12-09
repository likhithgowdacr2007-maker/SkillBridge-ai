import sys
sys.setrecursionlimit(10000)
d=open(0).read().split();n=int(d[0]);i=1;adj={}
class Node:
    def __init__(s,v):s.v=v;s.nb=[]
for v in range(1,n+1):
    k=int(d[i]);i+=1;adj[v]=list(map(int,d[i:i+k]));i+=k
orig={v:Node(v) for v in adj}
for v in adj:orig[v].nb=[orig[w] for w in adj[v]]
cp={}
def clone(u):
    if u in cp:return cp[u]
    c=Node(u.v);cp[u]=c
    for w in u.nb:c.nb.append(clone(w))
    return c
root=clone(orig[1]);seen=set();o=[]
def dfs(u):
    seen.add(u.v);o.append(u.v)
    for w in u.nb:
        if w.v not in seen:dfs(w)
dfs(root);print(*o)
