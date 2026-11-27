import json,glob,collections,sys,os
root=sys.argv[1]
Q={}
for f in glob.glob(os.path.join(root,'QuestTemplates/*.json')):
    d=json.load(open(f)); Q[d['m_questName']]=d
R={n:False for n in Q}
def ev(o):
    t=o.get('$type','').split(',')[0].split('.')[-1]
    if t=='RequirementList':
        return fold(o.get('m_requirements') or [])
    if t in('ReqHasEntry','ReqHasQuest') and o.get('m_questName'):
        q=o['m_questName']
        if o.get('m_applyNOT'): return True
        if t=='ReqHasEntry' and not o.get('m_isQuestRegistry',True): return True
        return R.get(q,False)
    return True
def fold(lst):
    acc=None
    for r in lst:
        v=ev(r)
        if acc is None: acc=v
        elif r.get('m_operator')=='ROP_OR': acc=acc or v
        else: acc=acc and v
    return True if acc is None else acc
changed=True
while changed:
    changed=False
    for n,d in Q.items():
        if not R[n]:
            req=d['m_requirements']
            ok=fold(req.get('m_requirements') or []) if req else True
            if ok: R[n]=True; changed=True
blocked=[n for n in Q if not R[n]]
def world(n): return n.split('-')[0]
tot=collections.Counter(world(n) for n in Q if Q[n]['m_mainline'])
bl=collections.Counter(world(n) for n in blocked if Q[n]['m_mainline'])
print('mainline per world: total / blocked')
for w in tot: print(f'  {w}: {tot[w]} / {bl[w]}')
print('all blocked',len(blocked),'of',len(Q))
# root causes: missing quests that blocked ones depend on directly
def deps(o,acc):
    if isinstance(o,dict):
        if o.get('m_questName') and not o.get('m_applyNOT'): acc.add(o['m_questName'])
        for v in o.values(): deps(v,acc)
    elif isinstance(o,list): [deps(v,acc) for v in o]
    return acc
miss=collections.Counter()
for n in blocked:
    for q in deps(Q[n]['m_requirements'],set()):
        if q not in Q: miss[q]+=1
print('missing prerequisite quests (direct dependents among blocked):',miss.most_common())
json.dump({'blocked':sorted(blocked)},open(sys.argv[2],'w'),indent=1)
