from collections import Counter
s,t=open(0).read().split();print('true' if Counter(s)==Counter(t) else 'false')
