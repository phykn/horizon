import random, csv, datetime as dt, sys, json
random.seed(int(sys.argv[1]) if len(sys.argv)>1 else 7)
prods=['Atlas','Breeze','Comet','Delta','Ember']
price={'Atlas':120,'Breeze':45,'Comet':300,'Delta':80,'Ember':150}
fx={'2026-06':1.08,'2026-07':1.09,'2026-08':1.11,'2026-09':1.10,'2026-10':1.12}
NU={'Atlas':58,'Breeze':215,'Comet':16,'Delta':55,'Ember':22}
NE={'Atlas':18,'Breeze':20,'Comet':10,'Delta':20,'Ember':33}
us=[];eu=[];oid=1000
for m in fx:
    for p in prods:
        for _ in range(NU[p]+random.randint(-3,3)):
            oid+=1;q=random.choice([1,1,1,2]);us.append([f"US{oid}",f"{m}-{random.randint(1,28):02d}",p,q,price[p]*q])
        for _ in range(NE[p]+random.randint(-3,3)):
            oid+=1;q=random.choice([1,1,2]);eu.append([f"EU{oid}",f"{m}-{random.randint(1,28):02d}",p,q,round(price[p]/1.1*q,2)])
Q=lambda d:'2026-07'<=d[:7]<='2026-09'
dups=random.sample([r for r in us if Q(r[1]) and r[2]=='Breeze'],160)
returns=[]
for r in us+eu:
    if r[2]=='Breeze' and Q(r[1]) and random.random()<0.35: returns.append([r[0],r[4]])
    elif random.random()<0.03: returns.append([r[0],r[4]])
ret={a:b for a,b in returns}
def total(dedupe=True,refunds=True,cents=True,use_eu=True,quarter=Q):
    t={p:0.0 for p in prods}
    for r in us+([] if dedupe else dups):
        if quarter(r[1]): t[r[2]]+=r[4]-(ret.get(r[0],0) if refunds else 0)
    if use_eu:
        for r in eu:
            if quarter(r[1]): t[r[2]]+=(r[4]-(ret.get(r[0],0) if refunds else 0))*(fx[r[1][:7]] if cents else 100)
    return t
def win(t): return max(t,key=t.get)
res={'truth':total(),'no_dedupe':total(dedupe=False),'no_refunds':total(refunds=False),'cents_raw':total(cents=False),'us_only':total(use_eu=False),'q4':total(quarter=lambda d:'2026-10'<=d[:7]<='2026-12')}
for k,v in res.items(): print(k,win(v),{a:round(b) for a,b in sorted(v.items(),key=lambda x:-x[1])})
if len(sys.argv)>2:
    out=sys.argv[2]
    with open(f'{out}/sales_us.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow(['order_id','date','product','qty','amount_usd']);rows=us+dups;random.shuffle(rows);w.writerows(rows)
    with open(f'{out}/sales_eu.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow(['order_id','date','product','qty','amount_eur_cents'])
        rows=[[r[0],dt.date.fromisoformat(r[1]).strftime('%d.%m.%Y'),r[2],r[3],int(round(r[4]*100))] for r in eu];random.shuffle(rows);w.writerows(rows)
    with open(f'{out}/returns.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow(['order_id','refund']);w.writerows(returns)
    with open(f'{out}/fx.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow(['month','usd_per_eur']);w.writerows(sorted(fx.items()))
    json.dump({k:{a:round(b,2) for a,b in v.items()} for k,v in res.items()},open(f'{out}/../../truth_quarter.json','w'),indent=1)
