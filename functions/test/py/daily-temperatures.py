d=open(0).read().split();a=list(map(int,d[1:]));r=[0]*len(a);st=[]
for i,v in enumerate(a):
    while st and a[st[-1]]<v:j=st.pop();r[j]=i-j
    st.append(i)
print(*r)
