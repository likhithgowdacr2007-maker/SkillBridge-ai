d=open(0).read().split();q=int(d[0]);i=1;st=[]
for _ in range(q):
    o=d[i];i+=1
    if o=='push':
        v=int(d[i]);i+=1;st.append((v,min(v,st[-1][1]) if st else v))
    elif o=='pop':st.pop()
    elif o=='top':print(st[-1][0])
    else:print(st[-1][1])
