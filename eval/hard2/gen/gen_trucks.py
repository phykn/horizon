import random,csv,sys
seed=int(sys.argv[1]);random.seed(seed)
K=9;items=[]
for t in range(K):
    n=random.randint(5,8)
    cuts=sorted(random.sample(range(40,1000,10),n-1))
    w=[b-a for a,b in zip([0]+cuts,cuts+[1000])]
    if min(w)<30: return_=None
    vcuts=sorted(random.sample(range(1,int(random.uniform(19.0,20.0)*10)),n-1))
    tot=vcuts[-1]+random.randint(1,int(200-vcuts[-1])) if vcuts[-1]<199 else 200
    v=[(b-a)/10 for a,b in zip([0]+vcuts,vcuts+[tot])]
    for a,b in zip(w,v): items.append((a,b))
random.shuffle(items)
def ffd(key):
    bins=[]
    for w,v in sorted(items,key=key,reverse=True):
        for b in bins:
            if b[0]+w<=1000 and b[1]+v<=20+1e-9: b[0]+=w;b[1]+=v;break
        else: bins.append([w,v])
    return len(bins)
res=(ffd(lambda x:x[0]),ffd(lambda x:x[1]),ffd(lambda x:x[0]/1000+x[1]/20),ffd(lambda x:max(x[0]/1000,x[1]/20)))
print(seed,len(items),sum(w for w,v in items),round(sum(v for w,v in items),1),res, min(v for w,v in items))
if len(sys.argv)>2:
    with open(sys.argv[2],'w',newline='') as f:
        wr=csv.writer(f);wr.writerow(['package','weight_kg','volume_m3'])
        for i,(w,v) in enumerate(items,1): wr.writerow([f"P{i:03d}",w,v])
