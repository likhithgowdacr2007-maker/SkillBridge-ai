d=open(0).read().split();q=int(d[0]);i=1;a=[];b=[]
def mv():
    if not b:
        while a:b.append(a.pop())
for _ in range(q):
    o=d[i];i+=1
    if o=='push':a.append(int(d[i]));i+=1
    elif o=='pop':mv();print(b.pop())
    elif o=='peek':mv();print(b[-1])
    else:print('true' if not a and not b else 'false')
