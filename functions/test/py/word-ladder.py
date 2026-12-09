from collections import deque
d=open(0).read().split();b,e,n=d[0],d[1],int(d[2]);w=set(d[3:3+n])
if e not in w:print(0)
else:
    q=deque([(b,1)]);seen={b};ans=0
    while q:
        x,k=q.popleft()
        if x==e:ans=k;break
        for i in range(len(x)):
            for c in 'abcdefghijklmnopqrstuvwxyz':
                y=x[:i]+c+x[i+1:]
                if y in w and y not in seen:seen.add(y);q.append((y,k+1))
    print(ans)
