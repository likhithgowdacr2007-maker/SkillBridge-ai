d=open(0).read().split();R,C=int(d[0]),int(d[1]);g=[list(x) for x in d[2:2+R]];n=0
for i in range(R):
    for j in range(C):
        if g[i][j]=='1':
            n+=1;g[i][j]='0';st=[(i,j)]
            while st:
                x,y=st.pop()
                for a,b in((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
                    if 0<=a<R and 0<=b<C and g[a][b]=='1':g[a][b]='0';st.append((a,b))
print(n)
