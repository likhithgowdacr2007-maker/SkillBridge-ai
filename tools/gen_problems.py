#!/usr/bin/env python3
"""
Generates the coding problem bank.

  functions/data/tests/<slug>.json PRIVATE  - hidden + sample tests, deployed with Cloud Functions only
  public/coding-problems.json    PUBLIC   - statements, formats and the sample tests students may see

Expected outputs are produced by the reference solutions below (cross-checked against brute force).
Run:  python3 tools/gen_problems.py
"""
import json, random, os, itertools, collections, heapq
from functools import lru_cache

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = []  # registry

def problem(slug, title, diff, topic, desc, infmt, outfmt, constraints, samples, solve, gen, brute=None, float_out=False, tl=2):
    P.append(dict(slug=slug, title=title, diff=diff, topic=topic, desc=desc, infmt=infmt, outfmt=outfmt,
                  constraints=constraints, samples=samples, solve=solve, gen=gen, brute=brute, float_out=float_out, tl=tl))

def toks(s): return s.split()
def ints(a): return ' '.join(map(str, a))
def tf(b): return 'true' if b else 'false'

# ---------------- tree helpers (level-order with null) ----------------
def tree_from(tk):
    m = int(tk[0]); a = tk[1:1+m]
    if not a or a[0] == 'null': return None
    root = [int(a[0]), None, None]; q = collections.deque([root]); i = 1
    while q and i < len(a):
        n = q.popleft()
        if i < len(a):
            if a[i] != 'null': n[1] = [int(a[i]), None, None]; q.append(n[1])
            i += 1
        if i < len(a):
            if a[i] != 'null': n[2] = [int(a[i]), None, None]; q.append(n[2])
            i += 1
    return root

def tree_to(root):
    if not root: return []
    out = []; q = collections.deque([root])
    while q:
        n = q.popleft()
        if n is None: out.append('null')
        else: out.append(str(n[0])); q.append(n[1]); q.append(n[2])
    while out and out[-1] == 'null': out.pop()
    return out

def rand_tree_tokens(r, n, lo=-50, hi=50, distinct=False):
    """random binary tree with exactly n nodes, serialised level-order."""
    if n == 0: return '0'
    vals = r.sample(range(lo, hi+1), n) if distinct else [r.randint(lo, hi) for _ in range(n)]
    nodes = [[v, None, None] for v in vals]; root = nodes[0]; free = [(root, 0), (root, 1)]
    for nd in nodes[1:]:
        k = r.randrange(len(free)); par, side = free.pop(k)
        par[1+side] = nd; free.append((nd, 0)); free.append((nd, 1))
    ser = tree_to(root)
    return str(len(ser)) + ' ' + ' '.join(ser)

# ======================================================================
# 1 Two Sum
# ======================================================================
def two_sum(inp):
    t = toks(inp); n = int(t[0]); a = list(map(int, t[1:1+n])); tg = int(t[1+n]); seen = {}
    for i, v in enumerate(a):
        if tg - v in seen: return f"{seen[tg-v]} {i}"
        seen[v] = i
def two_sum_brute(inp):
    t = toks(inp); n = int(t[0]); a = list(map(int, t[1:1+n])); tg = int(t[1+n])
    for i in range(n):
        for j in range(i+1, n):
            if a[i]+a[j] == tg: return f"{i} {j}"
def two_sum_gen(r, k):
    n = [2, 3, 5, 10, 30, 200, 1000, 5000, 20000, 20000][min(k, 9)] if k < 10 else 50
    rng = 20 if k < 2 else 10**9
    for _ in range(2000):
        nn = min(n, 2*rng)
        a = r.sample(range(-rng, rng+1), nn); i, j = r.sample(range(nn), 2); tg = a[i]+a[j]
        c = collections.Counter(a); pairs = 0
        for v in a:
            w = tg - v
            pairs += c.get(w, 0) - (1 if w == v else 0)
        if pairs//2 == 1:
            return f"{nn}\n{ints(a)}\n{tg}\n"
    raise RuntimeError('two_sum_gen failed')
problem('two-sum', 'Two Sum', 'Easy', 'Arrays',
 'Given an array of integers and a target, find the two different positions whose values add up to the target. Exactly one such pair exists. Print the two 0-based indices in ascending order.',
 'Line 1: n. Line 2: n integers. Line 3: target.', 'Two integers i j with i < j, separated by a space.',
 ['2 <= n <= 20000', '-10^9 <= values <= 10^9', 'Exactly one valid pair exists'],
 ['4\n2 7 11 15\n9\n', '3\n3 2 4\n6\n'], two_sum, two_sum_gen, two_sum_brute)

# 2 Best time to buy and sell stock
def stock(inp):
    t = toks(inp); n = int(t[0]); a = list(map(int, t[1:1+n])); lo = a[0]; best = 0
    for v in a: lo = min(lo, v); best = max(best, v-lo)
    return str(best)
def stock_brute(inp):
    t = toks(inp); n = int(t[0]); a = list(map(int, t[1:1+n]))
    return str(max([0]+[a[j]-a[i] for i in range(n) for j in range(i+1, n)]))
def stock_gen(r, k):
    n = [1, 2, 5, 8, 20, 100, 1000, 10000, 100000, 50][min(k, 9)]
    if k == 3: a = list(range(8, 0, -1))
    else: a = [r.randint(0, 10**4) for _ in range(n)]
    return f"{n if k != 3 else 8}\n{ints(a)}\n"
problem('best-time-to-buy-and-sell-stock', 'Best Time to Buy and Sell Stock', 'Easy', 'Arrays',
 'Prices[i] is the price of a stock on day i. Choose one day to buy and a LATER day to sell. Print the maximum profit, or 0 if no profit is possible.',
 'Line 1: n. Line 2: n prices.', 'One integer: the maximum profit.',
 ['1 <= n <= 100000', '0 <= price <= 10000'], ['6\n7 1 5 3 6 4\n', '5\n7 6 4 3 1\n'], stock, stock_gen, stock_brute)

# 3 Maximum Subarray
def maxsub(inp):
    t = toks(inp); n = int(t[0]); a = list(map(int, t[1:1+n])); cur = best = a[0]
    for v in a[1:]: cur = max(v, cur+v); best = max(best, cur)
    return str(best)
def maxsub_brute(inp):
    t = toks(inp); n = int(t[0]); a = list(map(int, t[1:1+n]))
    return str(max(sum(a[i:j]) for i in range(n) for j in range(i+1, n+1)))
def maxsub_gen(r, k):
    n = [1, 1, 5, 9, 20, 100, 1000, 10000, 100000, 30][min(k, 9)]
    if k == 2: a = [-3, -1, -2, -5, -4]
    else: a = [r.randint(-100, 100) for _ in range(n)]
    return f"{len(a)}\n{ints(a)}\n"
problem('maximum-subarray', 'Maximum Subarray', 'Medium', 'Arrays',
 'Find the contiguous, non-empty subarray with the largest sum and print that sum.',
 'Line 1: n. Line 2: n integers.', 'One integer: the largest subarray sum.',
 ['1 <= n <= 100000', '-10^4 <= value <= 10^4'], ['9\n-2 1 -3 4 -1 2 1 -5 4\n', '1\n1\n'], maxsub, maxsub_gen, maxsub_brute)

# 4 Product of array except self
def pes(inp):
    t = toks(inp); n = int(t[0]); a = list(map(int, t[1:1+n])); out = [1]*n; p = 1
    for i in range(n): out[i] = p; p *= a[i]
    p = 1
    for i in range(n-1, -1, -1): out[i] *= p; p *= a[i]
    return ints(out)
def pes_brute(inp):
    t = toks(inp); n = int(t[0]); a = list(map(int, t[1:1+n])); out = []
    for i in range(n):
        p = 1
        for j in range(n):
            if j != i: p *= a[j]
        out.append(p)
    return ints(out)
def pes_gen(r, k):
    n = [2, 3, 4, 6, 10, 20, 100, 1000, 10000, 8][min(k, 9)]
    a = [r.randint(-5, 5) for _ in range(n)]
    if k == 1: a = [0, 0, 3]
    if k == 2: a = [1, 2, 0, 4]
    if k in (8,): a = [r.choice([1, 1, 1, -1]) for _ in range(n)]
    return f"{len(a)}\n{ints(a)}\n"
problem('product-of-array-except-self', 'Product of Array Except Self', 'Medium', 'Arrays',
 'Print an array where output[i] equals the product of every element except nums[i]. Do not use division.',
 'Line 1: n. Line 2: n integers.', 'n integers separated by spaces.',
 ['2 <= n <= 10000', 'Every product fits in a 64-bit signed integer'], ['4\n1 2 3 4\n', '5\n-1 1 0 -3 3\n'], pes, pes_gen, pes_brute)

# 5 Valid anagram
def anagram(inp):
    s, t = toks(inp); return tf(sorted(s) == sorted(t))
def anagram_gen(r, k):
    al = 'abcdefghijklmnopqrstuvwxyz'
    n = [1, 1, 3, 5, 10, 50, 500, 5000, 50000, 8][min(k, 9)]
    s = ''.join(r.choice(al[:r.choice([2, 5, 26])]) for _ in range(n)); t = list(s); r.shuffle(t); t = ''.join(t)
    if k % 2 == 1:
        i = r.randrange(n); c = r.choice(al); t = t[:i]+c+t[i+1:]
    if k == 2: s, t = 'abc', 'abd'
    if k == 4: s, t = 'aab', 'abb'
    return f"{s}\n{t}\n"
problem('valid-anagram', 'Valid Anagram', 'Easy', 'Strings',
 'Print true if the second word is made of exactly the same letters as the first, each used the same number of times. Otherwise print false.',
 'Line 1: string s. Line 2: string t. (lowercase letters)', 'true or false (lowercase).',
 ['1 <= length <= 50000', 'Lowercase English letters only'], ['anagram\nnagaram\n', 'rat\ncar\n'], anagram, anagram_gen)

# 6 Longest substring without repeating characters
def lswr(inp):
    s = toks(inp)[0]; last = {}; st = best = 0
    for i, c in enumerate(s):
        if c in last and last[c] >= st: st = last[c]+1
        last[c] = i; best = max(best, i-st+1)
    return str(best)
def lswr_brute(inp):
    s = toks(inp)[0]; best = 0
    for i in range(len(s)):
        for j in range(i+1, len(s)+1):
            if len(set(s[i:j])) == j-i: best = max(best, j-i)
    return str(best)
def lswr_gen(r, k):
    n = [1, 2, 6, 10, 25, 100, 1000, 10000, 50000, 12][min(k, 9)]
    al = 'abcdefghijklmnopqrstuvwxyz0123456789'
    s = ''.join(r.choice(al[:r.choice([2, 4, 10, 36])]) for _ in range(n))
    if k == 1: s = 'aa'
    if k == 7: s = 'abcdefghij'*1000
    return s+'\n'
problem('longest-substring-without-repeating-characters', 'Longest Substring Without Repeating Characters', 'Medium', 'Strings',
 'Print the length of the longest substring that has no repeated characters.',
 'One line: the string s (letters and digits, no spaces).', 'One integer.',
 ['1 <= length <= 50000'], ['abcabcbb\n', 'pwwkew\n'], lswr, lswr_gen, lswr_brute)

# 7 Longest palindromic substring (length)
def lps(inp):
    s = toks(inp)[0]; best = 1
    for c in range(len(s)):
        for l, r_ in ((c, c), (c, c+1)):
            while l >= 0 and r_ < len(s) and s[l] == s[r_]: l -= 1; r_ += 1
            best = max(best, r_-l-1)
    return str(best)
def lps_brute(inp):
    s = toks(inp)[0]; best = 1
    for i in range(len(s)):
        for j in range(i+1, len(s)+1):
            if s[i:j] == s[i:j][::-1]: best = max(best, j-i)
    return str(best)
def lps_gen(r, k):
    n = [1, 2, 5, 9, 20, 60, 200, 1000, 1500, 15][min(k, 9)]
    s = ''.join(r.choice('ab' if k % 2 else 'abcde') for _ in range(n))
    if k == 6: s = 'a'*200
    if k == 8: h = ''.join(r.choice('abc') for _ in range(700)); s = h+'x'+h[::-1]
    return s+'\n'
problem('longest-palindromic-substring', 'Longest Palindromic Substring', 'Medium', 'Strings',
 'Find the longest substring that reads the same forwards and backwards. To keep checking exact, print only its LENGTH.',
 'One line: the string s (letters and digits, no spaces).', 'One integer: the length of the longest palindromic substring.',
 ['1 <= length <= 2000'], ['babad\n', 'cbbd\n'], lps, lps_gen, lps_brute)

# 8 Reverse linked list
def revll(inp):
    t = toks(inp); n = int(t[0]); return ints(list(map(int, t[1:1+n]))[::-1])
def revll_gen(r, k):
    n = [0, 1, 2, 5, 10, 30, 200, 1000, 5000, 100000][min(k, 9)]
    return f"{n}\n{ints([r.randint(-5000, 5000) for _ in range(n)])}\n"
problem('reverse-linked-list', 'Reverse Linked List', 'Easy', 'Linked Lists',
 'A singly linked list is given by its values from head to tail. Build it, reverse it by re-pointing the links, then print the values from the new head. Print an empty line if the list is empty.',
 'Line 1: n (number of nodes). Line 2: n values.', 'The reversed values separated by spaces.',
 ['0 <= n <= 100000'], ['5\n1 2 3 4 5\n', '2\n1 2\n'], revll, revll_gen)

# 9 Merge two sorted lists
def mergell(inp):
    t = toks(inp); n, m = int(t[0]), int(t[1]); a = list(map(int, t[2:2+n])); b = list(map(int, t[2+n:2+n+m]))
    return ints(sorted(a+b))
def mergell_gen(r, k):
    n = [0, 1, 0, 3, 5, 10, 100, 1000, 20000, 20000][min(k, 9)]; m = [1, 0, 0, 2, 7, 10, 150, 1000, 20000, 0][min(k, 9)]
    a = sorted(r.randint(-100, 100) for _ in range(n)); b = sorted(r.randint(-100, 100) for _ in range(m))
    return f"{n} {m}\n{ints(a)}\n{ints(b)}\n"
problem('merge-two-sorted-lists', 'Merge Two Sorted Lists', 'Easy', 'Linked Lists',
 'Two sorted linked lists are given by their values. Merge them into one sorted list and print its values. Print an empty line if both are empty.',
 'Line 1: n m (lengths). Line 2: n values (sorted). Line 3: m values (sorted).', 'The merged values separated by spaces.',
 ['0 <= n, m <= 20000', 'Both lists are sorted in non-decreasing order'], ['3 3\n1 2 4\n1 3 4\n', '0 1\n\n0\n'], mergell, mergell_gen)

# 10 Linked list cycle
def llcycle(inp):
    t = toks(inp); n = int(t[0]); nx = list(map(int, t[1:1+n])); cur = 0; seen = set()
    while cur != -1:
        if cur in seen: return 'true'
        seen.add(cur); cur = nx[cur]
    return 'false'
def llcycle_gen(r, k):
    n = [1, 1, 2, 5, 8, 30, 200, 1000, 10000, 100000][min(k, 9)]
    nx = [i+1 for i in range(n)]; nx[-1] = -1
    if k % 2 == 0:
        nx[-1] = r.randrange(n)
    if k == 3: nx = [1, 2, 3, 1, -1]; n = 5
    if k == 5:
        nx = [i+1 for i in range(n)]; nx[-1] = -1
        # extra detached cycle that is NOT reachable from node 0
        nx[n-1] = n-1; nx[n-2] = -1  # node n-1 loops on itself but node 0 never reaches it
    return f"{n}\n{ints(nx)}\n"
problem('linked-list-cycle', 'Linked List Cycle', 'Easy', 'Linked Lists',
 'Node i has a pointer next[i] to another node (or -1 for null). Starting from the head, node 0, follow the pointers. Print true if you ever return to a node you have already visited (a cycle), or false if the list ends. Nodes that cannot be reached from the head do not matter.',
 'Line 1: n. Line 2: n integers, next[i] (-1 means null).', 'true or false (lowercase).',
 ['1 <= n <= 100000', '-1 <= next[i] < n'], ['4\n1 2 3 1\n', '3\n1 2 -1\n'], llcycle, llcycle_gen)

# 11 Valid parentheses
def vp(inp):
    s = toks(inp)[0]; st = []; pr = {')': '(', ']': '[', '}': '{'}
    for c in s:
        if c in '([{': st.append(c)
        else:
            if not st or st.pop() != pr[c]: return 'false'
    return tf(not st)
def vp_gen(r, k):
    n = [1, 2, 4, 6, 10, 20, 100, 1000, 20000, 50000][min(k, 9)]
    def balanced(m):
        out = []; st = []
        for _ in range(m//2):
            if st and r.random() < .5: out.append(st.pop())
            else:
                b = r.choice(['()', '[]', '{}']); out.append(b[0]); st.append(b[1])
        while st: out.append(st.pop())
        return ''.join(out)
    s = balanced(n - n % 2) or '()'
    if k % 3 == 1:
        i = r.randrange(len(s)); s = s[:i]+r.choice('()[]{}')+s[i+1:]
    if k == 2: s = '(]'
    if k == 3: s = '([)]'
    if k == 4: s = '(('
    if k == 0: s = ')'
    return s+'\n'
problem('valid-parentheses', 'Valid Parentheses', 'Easy', 'Stacks',
 'A string contains only the characters ( ) [ ] { }. Print true if every bracket is closed by the same type in the correct order, otherwise false.',
 'One line: the string s.', 'true or false (lowercase).',
 ['1 <= length <= 50000'], ['()[]{}\n', '(]\n'], vp, vp_gen)

# 12 Min stack
def minstack(inp):
    t = toks(inp); q = int(t[0]); i = 1; st = []; mn = []; out = []
    for _ in range(q):
        op = t[i]; i += 1
        if op == 'push':
            v = int(t[i]); i += 1; st.append(v); mn.append(v if not mn else min(v, mn[-1]))
        elif op == 'pop': st.pop(); mn.pop()
        elif op == 'top': out.append(str(st[-1]))
        elif op == 'getMin': out.append(str(mn[-1]))
    return '\n'.join(out)
def minstack_gen(r, k):
    q = [3, 5, 8, 12, 30, 100, 500, 2000, 20000, 15][min(k, 9)]; ops = []; size = 0
    for _ in range(q):
        c = r.random()
        if size == 0 or c < .45: ops.append(f"push {r.randint(-1000, 1000)}"); size += 1
        elif c < .6: ops.append('pop'); size -= 1
        elif c < .8: ops.append('top')
        else: ops.append('getMin')
    return f"{q}\n" + '\n'.join(ops) + '\n'
problem('min-stack', 'Min Stack', 'Medium', 'Stacks',
 'Design a stack that supports push, pop, top and getMin (the smallest value currently in the stack) in constant time. Process the commands in order. Print one line for every top and getMin command. push and pop print nothing. pop, top and getMin are never called on an empty stack.',
 'Line 1: q (number of commands). Then q commands, one per line: "push x", "pop", "top" or "getMin".', 'One line of output for each top / getMin command.',
 ['1 <= q <= 20000'], ['7\npush -2\npush 0\npush -3\ngetMin\npop\ntop\ngetMin\n', '4\npush 5\npush 7\ngetMin\ntop\n'], minstack, minstack_gen)

# 13 Daily temperatures
def daily(inp):
    t = toks(inp); n = int(t[0]); a = list(map(int, t[1:1+n])); out = [0]*n; st = []
    for i, v in enumerate(a):
        while st and a[st[-1]] < v: j = st.pop(); out[j] = i-j
        st.append(i)
    return ints(out)
def daily_brute(inp):
    t = toks(inp); n = int(t[0]); a = list(map(int, t[1:1+n])); out = []
    for i in range(n):
        d = 0
        for j in range(i+1, n):
            if a[j] > a[i]: d = j-i; break
        out.append(d)
    return ints(out)
def daily_gen(r, k):
    n = [1, 2, 5, 8, 20, 100, 1000, 10000, 100000, 12][min(k, 9)]
    a = [r.randint(30, 100) for _ in range(n)]
    if k == 2: a = [90, 80, 70, 60, 50]
    return f"{len(a)}\n{ints(a)}\n"
problem('daily-temperatures', 'Daily Temperatures', 'Medium', 'Stacks',
 'For every day, print how many days you must wait for a warmer temperature. Print 0 if there is no warmer day in the future.',
 'Line 1: n. Line 2: n temperatures.', 'n integers separated by spaces.',
 ['1 <= n <= 100000', '30 <= temperature <= 100'], ['8\n73 74 75 71 69 72 76 73\n', '3\n30 40 50\n'], daily, daily_gen, daily_brute)

# 14 Queue using stacks
def qus(inp):
    t = toks(inp); q = int(t[0]); i = 1; qu = collections.deque(); out = []
    for _ in range(q):
        op = t[i]; i += 1
        if op == 'push': qu.append(int(t[i])); i += 1
        elif op == 'pop': out.append(str(qu.popleft()))
        elif op == 'peek': out.append(str(qu[0]))
        elif op == 'empty': out.append(tf(not qu))
    return '\n'.join(out)
def qus_gen(r, k):
    q = [2, 4, 8, 12, 30, 100, 500, 2000, 20000, 15][min(k, 9)]; ops = []; size = 0
    for _ in range(q):
        c = r.random()
        if size == 0 or c < .45:
            if size == 0 and c > .8: ops.append('empty')
            else: ops.append(f"push {r.randint(-1000, 1000)}"); size += 1
        elif c < .65: ops.append('pop'); size -= 1
        elif c < .85: ops.append('peek')
        else: ops.append('empty')
    return f"{q}\n" + '\n'.join(ops) + '\n'
problem('implement-queue-using-stacks', 'Implement Queue using Stacks', 'Easy', 'Queues',
 'Build a first-in-first-out queue using only stack operations (two stacks). Process the commands in order. pop, peek and empty each print one line: pop prints the removed front value, peek prints the front value, empty prints true or false. push prints nothing. pop and peek are never called on an empty queue.',
 'Line 1: q. Then q commands, one per line: "push x", "pop", "peek" or "empty".', 'One line of output for each pop / peek / empty command.',
 ['1 <= q <= 20000'], ['6\npush 1\npush 2\npeek\npop\nempty\npop\n', '3\nempty\npush 4\nempty\n'], qus, qus_gen)

# 15 Number of recent calls
def recent(inp):
    t = toks(inp); q = int(t[0]); qu = collections.deque(); out = []
    for i in range(q):
        x = int(t[1+i]); qu.append(x)
        while qu[0] < x-3000: qu.popleft()
        out.append(str(len(qu)))
    return '\n'.join(out)
def recent_gen(r, k):
    q = [1, 3, 4, 8, 20, 100, 1000, 10000, 100000, 12][min(k, 9)]; tm = 0; a = []
    for _ in range(q):
        tm += r.choice([1, 1, 10, 500, 2999, 3000, 3001, 5000]) if k != 4 else r.randint(1, 3); a.append(tm)
    return f"{q}\n{ints(a)}\n"
problem('number-of-recent-calls', 'Number of Recent Calls', 'Easy', 'Queues',
 'Each number is the time t (in milliseconds) of a new ping, given in strictly increasing order. After every ping, print how many pings happened in the inclusive range [t - 3000, t] (including this one).',
 'Line 1: q. Line 2: q increasing times.', 'q lines: the count after each ping.',
 ['1 <= q <= 100000', 'Times are strictly increasing'], ['4\n1 100 3001 3002\n', '3\n10 3010 3011\n'], recent, recent_gen)

# ---- trees ----
def depth(n): return 0 if n is None else 1+max(depth(n[1]), depth(n[2]))
def tree_gen(distinct=False, lo=-50, hi=50, maxn=60):
    def g(r, k):
        n = [0, 1, 2, 3, 6, 10, 20, maxn, 25, 12][min(k, 9)]
        if k == 8: n = 300
        return rand_tree_tokens(r, n, lo, hi, distinct) + '\n'
    return g
def mdepth(inp): return str(depth(tree_from(toks(inp))))
problem('maximum-depth-of-binary-tree', 'Maximum Depth of Binary Tree', 'Easy', 'Trees',
 'A binary tree is given in level-order with the word null for missing children. Print its maximum depth: the number of nodes along the longest path from the root down to a leaf. An empty tree has depth 0.',
 'Line 1: m (number of tokens). Line 2: m tokens, each an integer or null. (m = 0 means an empty tree.)', 'One integer.',
 ['0 <= nodes <= 300'], ['7\n3 9 20 null null 15 7\n', '3\n1 null 2\n'], mdepth, tree_gen())

def inv(n):
    if n: n[1], n[2] = inv(n[2]), inv(n[1])
    return n
def invert(inp): return ' '.join(tree_to(inv(tree_from(toks(inp)))))
problem('invert-binary-tree', 'Invert Binary Tree', 'Easy', 'Trees',
 'Mirror the binary tree: swap the left and right child of every node. Print the new tree in level-order using null for missing children, without trailing nulls. Print an empty line for an empty tree.',
 'Line 1: m. Line 2: m tokens (integers or null) in level-order.', 'The inverted tree in the same level-order format.',
 ['0 <= nodes <= 300'], ['7\n4 2 7 1 3 6 9\n', '3\n2 1 3\n'], invert, tree_gen())

def isbst(n, lo=float('-inf'), hi=float('inf')):
    if n is None: return True
    if not (lo < n[0] < hi): return False
    return isbst(n[1], lo, n[0]) and isbst(n[2], n[0], hi)
def vbst(inp): return tf(isbst(tree_from(toks(inp))))
def bst_insert(root, v):
    if root is None: return [v, None, None]
    cur = root
    while True:
        side = 1 if v < cur[0] else 2
        if cur[side] is None: cur[side] = [v, None, None]; return root
        cur = cur[side]
def bst_gen(r, k):
    n = [0, 1, 3, 3, 7, 12, 25, 40, 100, 9][min(k, 9)]
    if k == 2: return '3\n5 6 4\n'          # 6 on the left of 5? no: 5,left 6,right 4 -> invalid
    if k == 3: return '7\n5 1 8 null null 6 9\n'  # 6 under 8 left is fine; 9 ok -> valid? (5: left1, right8; 8 left 6, right 9) valid
    root = None
    for v in r.sample(range(-100, 101), n): root = bst_insert(root, v)
    ser = tree_to(root)
    if k % 2 == 1 and n >= 3:
        # corrupt one value
        idx = [i for i, x in enumerate(ser) if x != 'null']; i = r.choice(idx); ser[i] = str(r.randint(-100, 100))
    if not ser: return '0\n'
    return f"{len(ser)} " + ' '.join(ser) + '\n'
problem('validate-binary-search-tree', 'Validate Binary Search Tree', 'Medium', 'Trees',
 'Print true if the binary tree is a valid binary search tree: for every node, ALL values in its left subtree are strictly smaller and ALL values in its right subtree are strictly larger. Otherwise print false. An empty tree is valid.',
 'Line 1: m. Line 2: m tokens (integers or null) in level-order.', 'true or false (lowercase).',
 ['0 <= nodes <= 300'], ['3\n2 1 3\n', '7\n5 1 4 null null 3 6\n'], vbst, bst_gen)

def levels(inp):
    root = tree_from(toks(inp)); out = []; cur = [root] if root else []
    while cur:
        out.append(ints([n[0] for n in cur])); nxt = []
        for n in cur:
            if n[1]: nxt.append(n[1])
            if n[2]: nxt.append(n[2])
        cur = nxt
    return '\n'.join(out)
problem('binary-tree-level-order-traversal', 'Binary Tree Level Order Traversal', 'Medium', 'Trees',
 'Print the node values level by level, from left to right. Each level goes on its own line. Print nothing for an empty tree.',
 'Line 1: m. Line 2: m tokens (integers or null) in level-order.', 'One line per level, values separated by spaces.',
 ['0 <= nodes <= 300'], ['7\n3 9 20 null null 15 7\n', '1\n1\n'], levels, tree_gen())

# 20 Number of islands
def islands(inp):
    t = toks(inp); R, C = int(t[0]), int(t[1]); g = [list(t[2+i]) for i in range(R)]; seen = set(); cnt = 0
    for i in range(R):
        for j in range(C):
            if g[i][j] == '1' and (i, j) not in seen:
                cnt += 1; st = [(i, j)]; seen.add((i, j))
                while st:
                    x, y = st.pop()
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        a, b = x+dx, y+dy
                        if 0 <= a < R and 0 <= b < C and g[a][b] == '1' and (a, b) not in seen: seen.add((a, b)); st.append((a, b))
    return str(cnt)
def islands_gen(r, k):
    R, C = [(1, 1), (1, 5), (3, 3), (4, 5), (5, 5), (10, 10), (30, 30), (100, 100), (200, 200), (6, 7)][min(k, 9)]
    p = [.5, .5, .5, .4, .3, .45, .5, .45, .4, .5][min(k, 9)]
    g = [''.join('1' if r.random() < p else '0' for _ in range(C)) for _ in range(R)]
    return f"{R} {C}\n" + '\n'.join(g) + '\n'
problem('number-of-islands', 'Number of Islands', 'Medium', 'Graphs',
 'The grid contains 1 (land) and 0 (water). An island is a group of land cells connected horizontally or vertically. Print the number of islands.',
 'Line 1: R C. Then R lines, each a string of C characters (0 or 1).', 'One integer.',
 ['1 <= R, C <= 200'], ['4 5\n11110\n11010\n11000\n00000\n', '3 5\n11000\n11000\n00100\n'], islands, islands_gen)

# 21 Course schedule
def course(inp):
    t = toks(inp); n, m = int(t[0]), int(t[1]); adj = [[] for _ in range(n)]; indeg = [0]*n
    for i in range(m):
        a, b = int(t[2+2*i]), int(t[3+2*i]); adj[b].append(a); indeg[a] += 1
    q = [i for i in range(n) if indeg[i] == 0]; seen = 0
    while q:
        x = q.pop(); seen += 1
        for y in adj[x]:
            indeg[y] -= 1
            if indeg[y] == 0: q.append(y)
    return tf(seen == n)
def course_gen(r, k):
    n = [2, 2, 3, 4, 6, 10, 50, 300, 1000, 8][min(k, 9)]; m = [1, 2, 3, 4, 6, 12, 80, 600, 3000, 10][min(k, 9)]
    m = min(m, n*(n-1)//2)
    order = list(range(n)); r.shuffle(order); edges = set()
    while len(edges) < m:
        i, j = r.sample(range(n), 2)
        if i > j: i, j = j, i
        edges.add((order[j], order[i]))  # a depends on b, consistent with 'order' => acyclic
    edges = list(edges)
    if k % 2 == 1:
        a, b = edges[0]; edges.append((b, a)) if (b, a) not in edges else None
        m = len(edges)
    if k == 1: n, edges, m = 2, [(1, 0), (0, 1)], 2
    s = f"{n} {len(edges)}\n" + '\n'.join(f"{a} {b}" for a, b in edges) + '\n'
    return s
problem('course-schedule', 'Course Schedule', 'Medium', 'Graphs',
 'There are n courses numbered 0 to n-1. Each pair "a b" means you must finish course b before course a. Print true if all courses can be finished, or false if the prerequisites contain a cycle.',
 'Line 1: n m. Then m lines, each "a b".', 'true or false (lowercase).',
 ['1 <= n <= 2000', '0 <= m <= 5000'], ['2 1\n1 0\n', '2 2\n1 0\n0 1\n'], course, course_gen)

# 22 Clone graph
def clone_graph(inp):
    t = toks(inp); n = int(t[0]); i = 1; adj = {}
    for v in range(1, n+1):
        k = int(t[i]); i += 1; adj[v] = list(map(int, t[i:i+k])); i += k
    seen = []; vis = set()
    def dfs(v):
        vis.add(v); seen.append(v)
        for w in adj[v]:
            if w not in vis: dfs(w)
    if n: dfs(1)
    return ints(seen)
def cg_gen(r, k):
    n = [1, 2, 3, 4, 6, 10, 25, 50, 100, 8][min(k, 9)]
    adj = {v: [] for v in range(1, n+1)}
    order = list(range(1, n+1)); r.shuffle(order)
    for idx in range(1, n):  # connect so the graph is connected
        a = order[idx]; b = order[r.randrange(idx)]; adj[a].append(b); adj[b].append(a)
    for _ in range(n):
        if n > 2:
            a, b = r.sample(range(1, n+1), 2)
            if b not in adj[a]: adj[a].append(b); adj[b].append(a)
    for v in adj: r.shuffle(adj[v])
    return f"{n}\n" + '\n'.join(f"{len(adj[v])} {ints(adj[v])}".strip() for v in range(1, n+1)) + '\n'
problem('clone-graph', 'Clone Graph', 'Medium', 'Graphs',
 'An undirected connected graph is given as adjacency lists (node labels 1..n). Make a deep copy of it (new node objects with the same labels and neighbours in the same order). To verify your copy, print the labels of the COPY visited in depth-first preorder starting from node 1, always taking neighbours in the stored order and skipping visited nodes.',
 'Line 1: n. Then n lines; line i holds k followed by the k neighbours of node i.', 'One line: the DFS preorder labels separated by spaces.',
 ['1 <= n <= 100', 'Graph is connected and undirected'], ['4\n2 2 4\n2 1 3\n2 2 4\n2 1 3\n', '1\n0\n'], clone_graph, cg_gen)

# 23 Word ladder
def ladder(inp):
    t = toks(inp); b, e, n = t[0], t[1], int(t[2]); words = set(t[3:3+n])
    if e not in words: return '0'
    q = collections.deque([(b, 1)]); seen = {b}
    while q:
        w, d = q.popleft()
        if w == e: return str(d)
        for i in range(len(w)):
            for c in 'abcdefghijklmnopqrstuvwxyz':
                x = w[:i]+c+w[i+1:]
                if x in words and x not in seen: seen.add(x); q.append((x, d+1))
    return '0'
def ladder_gen(r, k):
    L = [3, 3, 3, 4, 3, 4, 5, 5, 5, 3][min(k, 9)]; n = [4, 6, 8, 15, 30, 200, 500, 1500, 1500, 12][min(k, 9)]
    al = 'abcd' if k < 6 else 'abcde'
    n = min(n, (len(al)**L)//2)
    words = set()
    while len(words) < n: words.add(''.join(r.choice(al) for _ in range(L)))
    words = list(words); b = ''.join(r.choice(al) for _ in range(L)); e = r.choice(words)
    if k == 1: e = ''.join(r.choice('xyz') for _ in range(L))  # not in list
    if b == e: b = words[0] if words[0] != e else words[1]
    return f"{b} {e} {len(words)}\n{' '.join(words)}\n"
problem('word-ladder', 'Word Ladder', 'Hard', 'Graphs',
 'Change beginWord into endWord one letter at a time. Every word you step to must be in the word list (beginWord itself need not be). Print the number of words in the shortest sequence, counting beginWord and endWord. Print 0 if endWord is not in the list or no sequence exists.',
 'Line 1: beginWord endWord n. Line 2: n words (the list).', 'One integer.',
 ['All words have the same length (3 to 5) and use lowercase letters', '1 <= n <= 4000'],
 ['hit cog 6\nhot dot dog lot log cog\n', 'hit cog 5\nhot dot dog lot log\n'], ladder, ladder_gen)

# 24 Merge intervals
def mintervals(inp):
    t = toks(inp); n = int(t[0]); iv = sorted((int(t[1+2*i]), int(t[2+2*i])) for i in range(n)); out = []
    for a, b in iv:
        if out and a <= out[-1][1]: out[-1][1] = max(out[-1][1], b)
        else: out.append([a, b])
    return '\n'.join(f"{a} {b}" for a, b in out)
def mi_gen(r, k):
    n = [1, 2, 3, 5, 8, 20, 100, 1000, 20000, 10][min(k, 9)]; span = [10, 10, 10, 20, 30, 60, 300, 3000, 100000, 40][min(k, 9)]
    iv = []
    for _ in range(n):
        a = r.randint(0, span); iv.append((a, a+r.randint(0, max(1, span//(n+1)*2))))
    r.shuffle(iv)
    return f"{n}\n" + '\n'.join(f"{a} {b}" for a, b in iv) + '\n'
problem('merge-intervals', 'Merge Intervals', 'Medium', 'Sorting',
 'Merge all overlapping intervals (intervals that touch, like [1,4] and [4,5], also overlap). Print the merged intervals sorted by start, one per line.',
 'Line 1: n. Then n lines, each "start end".', 'One merged interval per line as "start end".',
 ['1 <= n <= 20000', '0 <= start <= end <= 100000'], ['4\n1 3\n2 6\n8 10\n15 18\n', '2\n1 4\n4 5\n'], mintervals, mi_gen)

# 25 Sort colors
def scol(inp):
    t = toks(inp); n = int(t[0]); return ints(sorted(map(int, t[1:1+n])))
def sc_gen(r, k):
    n = [1, 2, 3, 6, 10, 30, 100, 1000, 100000, 12][min(k, 9)]
    a = [r.randint(0, 2) for _ in range(n)]
    if k == 2: a = [2, 1, 0]
    return f"{n}\n{ints(a)}\n"
problem('sort-colors', 'Sort Colors', 'Medium', 'Sorting',
 'The array contains only 0, 1 and 2. Sort it in place so equal values are together in the order 0, 1, 2, without using a library sort, then print it.',
 'Line 1: n. Line 2: n values (each 0, 1 or 2).', 'The sorted array separated by spaces.',
 ['1 <= n <= 100000'], ['6\n2 0 2 1 1 0\n', '3\n2 0 1\n'], scol, sc_gen)

# 26 Binary search
def bs(inp):
    t = toks(inp); n = int(t[0]); a = list(map(int, t[1:1+n])); tg = int(t[1+n])
    lo, hi = 0, n-1
    while lo <= hi:
        m = (lo+hi)//2
        if a[m] == tg: return str(m)
        if a[m] < tg: lo = m+1
        else: hi = m-1
    return '-1'
def bs_gen(r, k):
    n = [1, 1, 2, 5, 10, 30, 100, 1000, 100000, 12][min(k, 9)]
    a = sorted(r.sample(range(-10**6, 10**6), n))
    tg = r.choice(a) if k % 2 == 0 else r.choice([x for x in range(-10**6, 10**6, 7919) if x not in a][:1])
    if k == 3: tg = a[0]
    if k == 5: tg = a[-1]
    return f"{n}\n{ints(a)}\n{tg}\n"
problem('binary-search', 'Binary Search', 'Easy', 'Searching',
 'Given a sorted array of distinct integers and a target, print the index of the target, or -1 if it is not present. Aim for O(log n).',
 'Line 1: n. Line 2: n sorted integers. Line 3: target.', 'One integer: the index or -1.',
 ['1 <= n <= 100000', 'Values are distinct and sorted ascending'], ['6\n-1 0 3 5 9 12\n9\n', '6\n-1 0 3 5 9 12\n2\n'], bs, bs_gen)

# 27 Search in rotated sorted array
def rot(inp):
    t = toks(inp); n = int(t[0]); a = list(map(int, t[1:1+n])); tg = int(t[1+n])
    return str(a.index(tg)) if tg in a else '-1'
def rot_gen(r, k):
    n = [1, 2, 3, 5, 8, 20, 100, 1000, 100000, 10][min(k, 9)]
    a = sorted(r.sample(range(-10**6, 10**6), n)); s = r.randrange(n); a = a[s:]+a[:s]
    tg = r.choice(a) if k % 2 == 0 else 2*10**6+k
    return f"{n}\n{ints(a)}\n{tg}\n"
problem('search-in-rotated-sorted-array', 'Search in Rotated Sorted Array', 'Medium', 'Searching',
 'A sorted array of distinct integers was rotated at an unknown pivot (for example 0 1 2 4 5 6 7 became 4 5 6 7 0 1 2). Print the index of the target, or -1 if absent. Aim for O(log n).',
 'Line 1: n. Line 2: n integers (the rotated array). Line 3: target.', 'One integer: the index or -1.',
 ['1 <= n <= 100000', 'Values are distinct'], ['7\n4 5 6 7 0 1 2\n0\n', '7\n4 5 6 7 0 1 2\n3\n'], rot, rot_gen)

# 28 Median of two sorted arrays
def median(inp):
    t = toks(inp); n, m = int(t[0]), int(t[1]); a = list(map(int, t[2:2+n])); b = list(map(int, t[2+n:2+n+m]))
    c = sorted(a+b); L = len(c)
    return f"{c[L//2]:.1f}" if L % 2 else f"{(c[L//2-1]+c[L//2])/2:.1f}"
def med_gen(r, k):
    n = [1, 0, 2, 3, 5, 10, 100, 1000, 50000, 4][min(k, 9)]; m = [0, 1, 2, 4, 5, 7, 300, 1000, 50000, 5][min(k, 9)]
    a = sorted(r.randint(-10**6, 10**6) for _ in range(n)); b = sorted(r.randint(-10**6, 10**6) for _ in range(m))
    return f"{n} {m}\n{ints(a)}\n{ints(b)}\n"
problem('median-of-two-sorted-arrays', 'Median of Two Sorted Arrays', 'Hard', 'Searching',
 'Find the median of two sorted arrays combined. If the total count is even, the median is the average of the two middle values. Print it with one digit after the decimal point (for example 2.0 or 2.5).',
 'Line 1: n m. Line 2: n sorted integers. Line 3: m sorted integers.', 'The median as a decimal number.',
 ['0 <= n, m <= 50000', '1 <= n + m'], ['2 1\n1 3\n2\n', '2 2\n1 2\n3 4\n'], median, med_gen, float_out=True)

# 29 Climbing stairs
def stairs(inp):
    n = int(toks(inp)[0]); a, b = 1, 1
    for _ in range(n-1): a, b = b, a+b
    return str(b if n > 0 else 1)
def st_gen(r, k):
    return f"{[1, 2, 3, 4, 5, 10, 20, 30, 40, 45][min(k, 9)] if k < 10 else r.randint(1, 45)}\n"
problem('climbing-stairs', 'Climbing Stairs', 'Easy', 'Dynamic Programming',
 'You climb a staircase of n steps taking 1 or 2 steps at a time. Print the number of distinct ways to reach the top.',
 'One integer n.', 'One integer: the number of ways.', ['1 <= n <= 45'], ['2\n', '3\n'], stairs, st_gen)

# 30 Coin change
def coin(inp):
    t = toks(inp); n, amt = int(t[0]), int(t[1]); cs = list(map(int, t[2:2+n])); INF = 10**9; dp = [0]+[INF]*amt
    for x in range(1, amt+1):
        for c in cs:
            if c <= x and dp[x-c]+1 < dp[x]: dp[x] = dp[x-c]+1
    return str(dp[amt] if dp[amt] < INF else -1)
def coin_brute(inp):
    t = toks(inp); n, amt = int(t[0]), int(t[1]); cs = list(map(int, t[2:2+n]))
    @lru_cache(None)
    def f(x):
        if x == 0: return 0
        best = 10**9
        for c in cs:
            if c <= x: best = min(best, f(x-c)+1)
        return best
    v = f(amt); return str(v if v < 10**9 else -1)
def coin_gen(r, k):
    n = [1, 1, 3, 3, 4, 5, 6, 8, 12, 4][min(k, 9)]; amt = [0, 3, 11, 7, 30, 63, 200, 3000, 10000, 27][min(k, 9)]
    cs = sorted(r.sample(range(1, 60 if k > 3 else 12), n))
    if k == 2: cs = [1, 2, 5]
    if k == 1: cs = [2]
    return f"{len(cs)} {amt}\n{ints(cs)}\n"
problem('coin-change', 'Coin Change', 'Medium', 'Dynamic Programming',
 'Given coin values (unlimited supply of each) and an amount, print the fewest coins that make exactly that amount, or -1 if it is impossible. An amount of 0 needs 0 coins.',
 'Line 1: n amount. Line 2: n coin values.', 'One integer.',
 ['1 <= n <= 12', '0 <= amount <= 10000'], ['3 11\n1 2 5\n', '1 3\n2\n'], coin, coin_gen, coin_brute)

# 31 LIS
def lis(inp):
    import bisect
    t = toks(inp); n = int(t[0]); a = list(map(int, t[1:1+n])); tails = []
    for v in a:
        i = bisect.bisect_left(tails, v)
        if i == len(tails): tails.append(v)
        else: tails[i] = v
    return str(len(tails))
def lis_brute(inp):
    t = toks(inp); n = int(t[0]); a = list(map(int, t[1:1+n])); dp = [1]*n
    for i in range(n):
        for j in range(i):
            if a[j] < a[i]: dp[i] = max(dp[i], dp[j]+1)
    return str(max(dp))
def lis_gen(r, k):
    n = [1, 2, 5, 8, 20, 100, 500, 1500, 2000, 12][min(k, 9)]
    a = [r.randint(-1000, 1000) for _ in range(n)]
    if k == 2: a = [5, 4, 3, 2, 1]
    if k == 3: a = [7, 7, 7, 7, 7, 7, 7, 7]
    return f"{len(a)}\n{ints(a)}\n"
problem('longest-increasing-subsequence', 'Longest Increasing Subsequence', 'Medium', 'Dynamic Programming',
 'Print the length of the longest STRICTLY increasing subsequence (elements keep their order but need not be next to each other).',
 'Line 1: n. Line 2: n integers.', 'One integer.',
 ['1 <= n <= 2000'], ['8\n10 9 2 5 3 7 101 18\n', '4\n0 1 0 3\n'], lis, lis_gen, lis_brute)

# 32 Edit distance
def edit(inp):
    a, b = toks(inp); m, n = len(a), len(b); dp = list(range(n+1))
    for i in range(1, m+1):
        prev = dp[0]; dp[0] = i
        for j in range(1, n+1):
            cur = dp[j]
            dp[j] = prev if a[i-1] == b[j-1] else 1+min(prev, dp[j], dp[j-1])
            prev = cur
    return str(dp[n])
def edit_brute(inp):
    a, b = toks(inp)
    @lru_cache(None)
    def f(i, j):
        if i == len(a): return len(b)-j
        if j == len(b): return len(a)-i
        if a[i] == b[j]: return f(i+1, j+1)
        return 1+min(f(i+1, j), f(i, j+1), f(i+1, j+1))
    return str(f(0, 0))
def edit_gen(r, k):
    m = [1, 3, 5, 8, 10, 20, 100, 400, 500, 7][min(k, 9)]; n = [1, 3, 7, 5, 12, 20, 90, 450, 500, 9][min(k, 9)]
    al = 'abcd' if k % 2 else 'abcdefghij'
    a = ''.join(r.choice(al) for _ in range(m)); b = ''.join(r.choice(al) for _ in range(n))
    if k == 2: a, b = 'horse', 'ros'
    return f"{a} {b}\n"
problem('edit-distance', 'Edit Distance', 'Hard', 'Dynamic Programming',
 'Print the minimum number of operations (insert a character, delete a character, or replace a character) needed to turn word1 into word2.',
 'One line: word1 word2 (separated by a space, lowercase letters).', 'One integer.',
 ['1 <= length <= 500'], ['horse ros\n', 'intention execution\n'], edit, edit_gen, edit_brute)

# ======================================================================
def build():
    tests = {}; public = []
    for p in P:
        r = random.Random('skillbridge:'+p['slug'])
        # sanity: brute-force cross-check of the reference on many small random inputs
        if p['brute']:
            for k in range(0, 6):
                for _ in range(40):
                    inp = p['gen'](r, k)
                    assert p['solve'](inp) == p['brute'](inp), (p['slug'], inp[:200])
        sample_in = p['samples']
        sample_out = [p['solve'](x) for x in sample_in]
        cases = [dict(input=i, output=o, hidden=False) for i, o in zip(sample_in, sample_out)]
        seen = set(sample_in)
        hidden = []
        for k in range(10):                      # k = 0..9 -> edge cases, mid sizes, one large case
            inp = p['gen'](r, k)
            if inp in seen: inp = p['gen'](r, k)
            seen.add(inp); hidden.append(inp)
        for _ in range(4):                       # extra random mid-size cases
            hidden.append(p['gen'](r, r.randint(3, 7)))
        for inp in hidden:
            cases.append(dict(input=inp, output=p['solve'](inp), hidden=True))
        tests[p['slug']] = dict(float=p['float_out'], tl=p['tl'], cases=cases)
        public.append(dict(id=p['slug'], title=p['title'], diff=p['diff'], topic=p['topic'], desc=p['desc'],
                           infmt=p['infmt'], outfmt=p['outfmt'], constraints=p['constraints'],
                           samples=[dict(input=i, output=o) for i, o in zip(sample_in, sample_out)],
                           tests=len(cases), tl=p['tl']))
    os.makedirs(os.path.join(ROOT, 'functions', 'data'), exist_ok=True)
    d = os.path.join(ROOT, 'functions', 'data', 'tests'); os.makedirs(d, exist_ok=True)
    for f in os.listdir(d): os.remove(os.path.join(d, f))
    for slug, t in tests.items(): json.dump(t, open(os.path.join(d, slug + '.json'), 'w'), separators=(',', ':'))
    json.dump(public, open(os.path.join(ROOT, 'public', 'coding-problems.json'), 'w'), indent=1)
    json.dump([dict(id=q['id'], diff=q['diff']) for q in public], open(os.path.join(ROOT, 'functions', 'data', 'meta.json'), 'w'))
    print(len(P), 'problems;', sum(len(t['cases']) for t in tests.values()), 'test cases;',
          sum(os.path.getsize(os.path.join(d, f)) for f in os.listdir(d))//1024, 'KB private')

if __name__ == '__main__':
    build()
