# python3 -I refresh.py STATE_FILE   -> writes offers.json, state.json and history.json, prints a summary
# python3 -I refresh.py docs /_blob/ID -> writes dataset.json
import json,re,html,subprocess,sys,datetime,concurrent.futures as cf
from zoneinfo import ZoneInfo
TODAY=datetime.datetime.now(ZoneInfo('America/Chicago')).date().isoformat()
if sys.argv[1]=='docs':
    assert re.fullmatch(r'/_blob/[0-9a-f]{32}',sys.argv[2]);n=sum(o['checked']=='live' for o in json.load(open('offers.json')))
    json.dump({'title':'Store listings','description':'%d in-stock listings read from live store pages; the rest are marked not checked. Brand and grade are assigned from each listing title.'%n,'source':{'kind':'file','url':sys.argv[2],'name':'offers.json','format':'json'},'updated':{'at':datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),'by':'Claude'},'schedule':'Daily at 12:00am Central','staleAfterHours':48},open('dataset.json','w'));sys.exit()
if sys.argv[1]=='targets':
    L=json.loads(json.load(open('history.json'))['lows']);n=0
    for l in open(sys.argv[2]):
        if '"target"' not in l:continue
        t=json.loads(l[l.find('{'):]);t=t.get('data',t);m=[x for x in L if x['ammo']==t['ammo'] and (not t.get('grade') or x['grade']==t['grade'])]
        if m:
            x=min(m,key=lambda x:x['low'])
            if x['low']<=float(t['target']):n+=1;print('TARGET MET: %s, %s: $%.3f per round (target $%.3f), %s at %s %s'%(t['ammo'],t.get('grade') or 'any grade',x['low'],float(t['target']),x['brand'],x['store'],x['url']))
    print('%d target(s) met'%n);sys.exit()
def rows(f):
    for l in open(f):
        i=l.find('{')
        if i<0:continue
        try:d=json.loads(l[i:])
        except ValueError:continue
        d=d.get('data',d)
        if 'rows' in d:return d['rows']
    sys.exit('RESULT: DO NOT PUBLISH (no saved rows found)')
prev=rows(sys.argv[1])
SG='https://sgammo.com/catalog/';BA='https://www.bulkammo.com/';AT='https://www.ammunitiontogo.com/';TB='https://www.targetbarn.com/'
CAL={'5.56 NATO':('rifle-ammo-sale/223-556mm-ammo','rifle/bulk-5.56x45-ammo','rifle-ammo-223-556','223-ammo'),
'6.5 Creedmoor':('rifle-ammo-sale/65-creedmoor-ammo','rifle/bulk-6.5-creedmoor-ammo','rifle-ammo-65-creedmoor','6.5mm-creedmoor-ammo'),
'6.5 Grendel':('rifle-ammo-sale/65-grendel-ammo','rifle/bulk-6.5mm-grendel-ammo','rifle-ammo-65-grendel',None),
'7.62x39':('rifle-ammo-sale/762x39-ammo','rifle/bulk-7.62x39mm-ammo','rifle-ammo-762x39','7.62x39mm-ammo'),
'7.62x51 NATO':('rifle-ammo-sale/308-win-762x51-ammo','rifle/bulk-.308-win-ammo','rifle-ammo-308-762-nato','308-ammo'),
'.30-06':('rifle-ammo-sale/30-06-ammo','rifle/bulk-30-06-springfield-ammo','rifle-ammo-3006','30-06-ammo'),
'300 BLK':('rifle-ammo-sale/300-aac-blackout-ammo','rifle/bulk-.300-aac-blackout-ammo','rifle-ammo-300-aac-blackout','300-blackout-ammo'),
'45 ACP':('pistol-ammo-sale/45-auto-acp-ammo','handgun/bulk-.45-acp-ammo','pistol-ammo-45-acp','45-acp-ammo'),
'40 S&W':('pistol-ammo-sale/40-cal-ammo','handgun/bulk-.40-s-w-ammo','pistol-ammo-40-sw','40-cal-ammo'),
'9mm':('pistol-ammo-sale/9mm-luger-ammo','handgun/bulk-9mm-ammo','pistol-ammo-9mm','9mm-ammo')}
BR=[(b,p or re.escape(b)) for b,p in [('Global Ordnance',''),('BPS',r'\bbps\b'),('Korean surplus','korean'),('Freedom Munitions','freedom'),('Sellier & Bellot','sell[i]?er'),('MaxxTech','maxx ?tech'),('Magtech',''),('CBC',r'\bcbc\b'),('Hornady','hornady|frontier'),('Federal','federal|american eagle|gold medal'),('Winchester','winchester|q3130'),('PMC',''),('Prvi Partizan','prvi|ppu'),('Black Hills',''),('Nosler',''),('Norma',''),('Lapua',''),('Remington',''),('Fiocchi',''),('Speer',''),('Blazer',''),('Barnes',''),('Berger',''),('Sig Sauer','sig sauer'),('Igman',''),('Wolf',''),('Tela Impex','tela'),('Sterling',''),('Belom',''),('Veteran',''),('Venom',''),('American Quality',''),('Saltech',''),('ADI',r'\badi\b|australian'),('IMI',r'\bimi\b'),('Aguila',''),('Ammo Inc','ammo,? inc'),('Armscor',''),('Underwood',''),('Browning',''),('Lake City',''),('Nemo',''),('Swiss P',r'swiss p\b'),('HSM',r'\bhsm\b'),('Independence',''),('Kaiser',''),('ZSR',''),('Barrett',''),('Scorpio','')]]
brand=lambda t:next((b for b,p in BR if re.search(p,t,re.I)),'Other')
def grade(t):
    if re.search(r'\bmatch|matchking|gold medal|\botm\b|bthp|hp ?-?bt|\bsmk\b|bt hollow point|hollow point (bt|boat)',t,re.I) and not re.search(r'hunt|varmint|\+p|deer',t,re.I):return 'Match grade'
    if re.search(r'soft point|\bsp\b|jhp|\bpsp',t,re.I):return
    if re.search(r'open tip|fmj|fmc|tmj|full metal|\bball\b|m193|m855|m80|xp193|\bmc\b',t,re.I):return 'Range grade'
def name(t):
    t=re.sub(r'^\s*[\d,]+ ?(rds|Rounds?)\b( of)?( in Ammo Can)?( (Metal Crate Canister|Flat Can|Canister|Crate|Case|Box|Can|Pack)\b)?\s*[-–]*\s*','',t)
    t=re.sub(r' - [\d,]+ Rounds of ',' ',t);t=re.sub(r'\*\*.*?\*\*','(steel case)',t).replace('™','');t=re.sub(r'\bAmmo For Sale\b','',t)
    return re.sub(r'\s+',' ',t).replace('Seller &','Sellier &').strip(' -–')
cl=lambda x:re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>',' ',x))).strip()
def get(u):
    p=subprocess.run(['curl','-sSL','--compressed','-m','30','-w','\n%{http_code}',u],capture_output=True)
    b,_,c=p.stdout.decode('utf8','ignore').rpartition('\n');return b if c=='200' else ''
jobs=[]
for c,(s,b,a,t) in CAL.items():
    jobs+=[('SGAmmo',c,SG+s+'/'),('BulkAmmo',c,BA+b),('AmmunitionToGo',c,AT+a),('AmmunitionToGo',c,AT+a+'?p=2'),('AmmunitionToGo',c,AT+a+'?p=3')]
    if t:jobs+=[('Target Barn',c,TB+t+'.php'),('Target Barn',c,TB+t+'.php?p=2')]
SPLIT={'SGAmmo':r'<h4 class="sgammo-content-product-item-mobile__title','BulkAmmo':r'<li class="item','AmmunitionToGo':r'<li class="b-product-list__item','Target Barn':r'<h2'}
P={};tiles={}
with cf.ThreadPoolExecutor(5) as e:pages=list(e.map(lambda j:get(j[2]),jobs))
for (s,c,u),t in zip(jobs,pages):
    t=re.sub(r'(?s)<(script|style|svg).*?</\1>','',t)
    for b in re.split(SPLIT[s],t)[1:]:
        m=re.search(r'<a[^>]+href="(https://[^"#]+)"[^>]*>(.*?)</a>',b,re.S)
        if not m:continue
        x=cl(b);T=cl(m[2]) or html.unescape((re.search(r'title="([^"]+)"',b) or [0,''])[1])
        pr=[float(v.replace(',','')) for v in re.findall(r'\$ ?([\d,]+(?:\.\d+)?)',x)];q=re.search(r'(\d[\d,]*) ?(?:rds|rounds?)\b',T,re.I)
        if not pr or not q:continue
        tiles[s]=tiles.get(s,0)+1;n=int(q[1].replace(',',''));price=pr[0];sp=re.search(r'(?:On Sale|Special Price):? ?\$ ?([\d,.]+)',x)
        if sp:price=float(sp[1].replace(',',''))
        elif s in('Target Barn','AmmunitionToGo') and 'special-price' in b and len(pr)>1:price=pr[1]
        st=re.search(r'(\d+\+?) *(?:In stock|Ready to Ship)|(Out of stock|Sold out)',x,re.I)
        if st and (st[2] or st[1]=='0') or not st and not re.search('add to cart|btn-cart',b,re.I) or not n or not price:continue
        if c=='5.56 NATO' and '5.56' not in T or c=='7.62x51 NATO' and not re.search(r'7\.62 ?x ?51',T):continue
        if re.search(r'plastic|blank|dummy|BVAC|reman|tracer|frangible',T,re.I):continue
        g=grade(T);nt=[];mm=[v for v in pr[1:] if price*.7<v<price]
        if not g:continue
        if re.search(r'corrosive',T,re.I) and not re.search('non-?corrosive',T,re.I):nt.append('Corrosive primers: clean the rifle after use')
        if s=='SGAmmo' and mm:nt.append('$%.2f each when buying more'%mm[0])
        if s!='SGAmmo' and price<pr[0]:nt.append('Sale; regular $%.2f'%pr[0])
        P[m[1]]=dict(ammo=c,grade=g,brand=brand(T),product=name(T),store=s,price=price,rounds=n,stock=(st[1]+' in stock') if st else 'In stock',note='; '.join(nt),checked='live',url=m[1])
cpr=lambda o:o['price']/o['rounds']
R=[]
for c in CAL:
  for g in('Match grade','Range grade'):
    L=sorted((o for o in P.values() if o['ammo']==c and o['grade']==g),key=cpr);pk=[];cnt=[]
    for o in L:
        b=o['brand']
        if (b,o['store']) in cnt or sum(k[0]==b for k in cnt)>=2:continue
        cnt.append((b,o['store']));pk.append(o)
    pk=pk[:14]
    for x in [next((o for o in L if o['store']==s),None) for s in SPLIT]+[next((o for o in L if o['rounds']<=50),None)]:
        if x and x not in pk:pk.append(x)
    R+=pk
ok={s for s,n in tiles.items() if n>=20}
# single-product pages
def one(s,price,n,url,stock='In stock',note='',**k):
    R.append({**dict(ammo='Rio RDL288',grade='Dove load',brand='Rio',product='Rio Dove Load 12 ga 2-3/4" 1 oz #8 (RDL288)'),**dict(store=s,price=float(price),rounds=n,stock=stock,note=note,checked='live',url=url),**k})
u='https://www.sportsmansoutdoorsuperstore.com/category.cfm/sportsman/shotgun-ammunition-for-sale/brand/rio';t=cl(get(u))
if 'Item Number' in t:
    ok.add("Sportsman's Outdoor Superstore")
    for seg in re.split(r'Rounds(?= (?:\(\d+ review|Rio ))',t):
        if re.search(r'Item Number: ?RDL288\b',seg) and 'Out of Stock' not in seg:
            v=re.findall(r'\$([\d.]+)',seg.split('/ round')[0]);v=[float(x) for x in v if float(x)>3]
            if v:one("Sportsman's Outdoor Superstore",v[-1],25,'https://www.sportsmansoutdoorsuperstore.com/products2.cfm/ID/378309/rdl288/rio-12-gauge-2.75')
u='https://centerfiresystems.com/collections/ammunition/products/rio-ammunition-dove-load-12-gauge-2-75-1-oz-8-shot-25-rd-box-or-case'
try:
    d=json.loads(get('https://centerfiresystems.com/products/'+u.split('/')[-1]+'.js'));ok.add('Centerfire Systems')
    for v in d['variants']:
        n=250 if '250' in v['title'] else 25
        if v['available']:one('Centerfire Systems',v['price']/100,n,u,note='Choose the 250-round case on the page' if n==250 else '')
except Exception:pass
u='https://highlandarmsllc.com/rio-rdl288-dove-load-12g-2-3-4-8-25-10/';t=get(u);m=re.search(r'"price": ?"([\d.]+)"',t)
if m:
    ok.add('Highland Arms');q=re.search(r'(\d+) in stock',cl(t))
    if 'schema.org/InStock' in t:one('Highland Arms',m[1],25,u,stock=(format(int(q[1]),',')+' in stock') if q else 'In stock')
u='https://www.als.com/magtech-ammo-762x51-147-grain-m80-ball-fmj-ammunition-500-rounds-10597266/p';t=get(u);m=re.search(r'"price": ?"?([\d.]+)',t)
if m:
    ok.add("Al's")
    if 'schema.org/InStock' in t:one("Al's",m[1],500,u,ammo='7.62x51 NATO',grade='Range grade',brand='Magtech',product='Magtech 147 gr M80 Ball FMJ')
live=len(R)
# stores that could not be read keep their last listings, marked not checked
for o in prev:
    if o['store'] in ok:continue
    o={k:v for k,v in o.items() if k!='id'}
    if o['checked']=='live':o['checked']='not checked';o['note']='Last read '+o.get('read_on','earlier')+('; '+o['note'] if o['note'] else '')
    R.append(o)
for i,o in enumerate(R):
    o['id']='r%d'%(i+1)
    if o['checked']=='live':o['read_on']=TODAY
key=lambda o:(o['url'],o['rounds']);old={key(o):o['price'] for o in prev if o['checked']=='live'}
new={key(o):o['price'] for o in R if o['checked']=='live'}
low=lambda rows,c:min((cpr(o) for o in rows if o['ammo']==c and o['checked']=='live'),default=None)
print('date',TODAY,'| live',live,'| total',len(R),'| stores read',sorted(ok),'| tiles',tiles)
print('price changes',sum(old[k]!=new[k] for k in old if k in new),'| new',len(new.keys()-old.keys()),'| gone',len(old.keys()-new.keys()))
for c in list(CAL)+['Rio RDL288']:print(c,'lowest was',low(prev,c),'now',low(R,c))
bad=[c for c in CAL if low(R,c) is None]
big=[s for s in SPLIT if s in ok]
jump=[c for c in CAL if low(prev,c) and low(R,c) and not .5<low(R,c)/low(prev,c)<2]
if live<100 or bad or len(big)<3 or jump:print('RESULT: DO NOT PUBLISH',dict(live=live,missing=bad,big_stores=big,suspicious_jump=jump));sys.exit(1)
json.dump(R,open('offers.json','w'),indent=0);json.dump({'rows':R},open('state.json','w'));
lows=[]
for c in list(CAL)+['Rio RDL288']:
    for g in('Match grade','Range grade','Dove load'):
        L=[o for o in R if o['ammo']==c and o['grade']==g and o['checked']=='live']
        if L:o=min(L,key=cpr);lows.append(dict(ammo=c,grade=g,low=round(cpr(o),4),brand=o['brand'],store=o['store'],url=o['url']))
json.dump(dict(date=TODAY,lows=json.dumps(lows)),open('history.json','w'))
print('RESULT: OK TO PUBLISH')
