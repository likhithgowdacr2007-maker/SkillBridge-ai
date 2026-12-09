s=open(0).read().split()[0];st=[];m={')':'(',']':'[','}':'{'};ok=True
for c in s:
    if c in m:
        if not st or st[-1]!=m[c]:ok=False;break
        st.pop()
    else:st.append(c)
print('true' if ok and not st else 'false')
