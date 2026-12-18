import sys,collections
sys.path.insert(0,"../fixtures/dupes")
from find_dupes import distance
def fast(names):
    idx=collections.defaultdict(list)
    for i,n in enumerate(names):
        keys={n}|{n[:k]+n[k+1:] for k in range(len(n))}
        for key in keys: idx[key].append(i)
    pairs=set()
    for v in idx.values():
        for a in range(len(v)):
            for b in range(a+1,len(v)):
                i,j=v[a],v[b]
                if distance(names[i],names[j])<=1: pairs.add((i,j))
    return pairs
names=[l.strip() for l in open("../fixtures/dupes/customers.txt") if l.strip()]
s=names[:1500]
naive={(i,j) for i in range(len(s)) for j in range(i+1,len(s)) if distance(s[i],s[j])<=1}
print('sample naive',len(naive),'fast',len(fast(s)),naive==fast(s))
import time;t=time.time();p=fast(names);print('full',len(p),round(time.time()-t,2),'s')
