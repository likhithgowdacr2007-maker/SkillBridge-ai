from collections import deque
d=open(0).read().split();q=deque()
for x in d[1:]:
    t=int(x);q.append(t)
    while q[0]<t-3000:q.popleft()
    print(len(q))
