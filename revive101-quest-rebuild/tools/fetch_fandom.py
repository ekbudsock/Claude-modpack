"""Fetch Fandom wiki quest pages for a test set, verifying each is a quest page in the expected world.
usage: python3 -I fetch_fandom.py <testset.json> <out dir> <World category, e.g. "Dragonspyre Quests">"""
import json,sys,os,urllib.request,urllib.parse
API="https://wizard101.fandom.com/api.php?"
def call(**p):
    p['format']='json'
    req=urllib.request.Request(API+urllib.parse.urlencode(p),headers={'User-Agent':'quest-research-script/0.1'})
    return json.load(urllib.request.urlopen(req,timeout=30))
def ok(title,cat):
    try: d=call(action='parse',page=title,prop='wikitext|categories',redirects=1)['parse']
    except Exception: return None
    cats={c['*'].replace('_',' ') for c in d['categories']}
    return d['wikitext']['*'] if ('Quests' in cats and cat in cats) else None
ts,out,cat=json.load(open(sys.argv[1])),sys.argv[2],sys.argv[3]
os.makedirs(out,exist_ok=True); report={}
for q in ts:
    t=q['title']; cands=[t,t+' (Quest)']
    try: cands+=[r['title'] for r in call(action='query',list='search',srsearch=t,srlimit=8)['query']['search']]
    except Exception: pass
    got=None
    for c in dict.fromkeys(cands):
        w=ok(c,cat)
        if w and (c.lower().startswith(t.lower()[:max(4,len(t)//2)]) or c==t+' (Quest)'):
            got=(c,w); break
    if got: open(os.path.join(out,q['id']+'.wiki'),'w').write(got[1]); report[q['id']]=got[0]
    else: report[q['id']]=None
    print(q['id'],t,'->',report[q['id']])
json.dump(report,open(os.path.join(out,'_sources.json'),'w'),indent=1)
