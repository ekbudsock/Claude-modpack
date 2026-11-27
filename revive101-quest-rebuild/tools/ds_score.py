"""Score blind quest specs against SpiralDB ground truth.
usage: python3 -I ds_score.py <spiraldb dir> <testset.json> <specs dir> [out.json]
Spec format (one <id>.json per quest):
{"id": "...", "prerequisites": ["QUEST-ID", ...],
 "goals": [{"type": "waypoint|bounty|persona|scavenge|achieverank",
            "destination_zone": "...", "persona_name": "...", "bounty_total": int}]}
"""
import json,sys,os
TYPES={'WaypointGoalTemplate':'waypoint','BountyGoalTemplate':'bounty','PersonaGoalTemplate':'persona',
       'ScavengeGoalTemplate':'scavenge','AchieveRankGoalTemplate':'achieverank'}
def truth(src,qid):
    d=json.load(open(f'{src}/QuestTemplates/questtemplates_{qid}.json'))
    goals=[{'type':TYPES.get(g['$type'].split(',')[0].split('.')[-1],'other'),
            'destination_zone':g.get('m_destinationZone') or '',
            'persona_name':g.get('m_personaName') or '',
            'bounty_total':g.get('m_bountyTotal') or g.get('m_scavengeTotal') or 0} for g in d['m_goals'] or []]
    pre=set()
    def w(o):
        if isinstance(o,dict):
            if o.get('m_questName') and not o.get('m_applyNOT'): pre.add(o['m_questName'])
            for v in o.values(): w(v)
        elif isinstance(o,list): [w(v) for v in o]
    w(d['m_requirements'])
    return {'level':d['m_questLevel'],'prerequisites':sorted(pre),'goals':goals}
def match_goals(t,p):
    # greedy: pair each true goal with an unused predicted goal of same type, preferring same zone
    used=set(); pairs=[]
    for tg in t:
        cands=[i for i,pg in enumerate(p) if i not in used and pg.get('type')==tg['type']]
        cands.sort(key=lambda i:(p[i].get('destination_zone')!=tg['destination_zone']))
        if cands: used.add(cands[0]); pairs.append((tg,p[cands[0]]))
    return pairs
def score(t,p):
    r={}
    tp,pp=set(t['prerequisites']),set(p.get('prerequisites') or [])
    r['prereq_exact']=int(tp==pp)
    r['prereq_f1']=(2*len(tp&pp)/(len(tp)+len(pp))) if (tp or pp) else 1.0
    tg,pg=t['goals'],p.get('goals') or []
    r['goal_count']=int(len(tg)==len(pg))
    r['goal_types_exact']=int(sorted(g['type'] for g in tg)==sorted(g.get('type') for g in pg))
    pairs=match_goals(tg,pg)
    r['goal_type_recall']=len(pairs)/len(tg) if tg else 1.0
    def frac(key,rel=lambda a,b:a==b,applies=lambda g:True):
        rel_pairs=[(a,b) for a,b in pairs if applies(a)]
        tot=sum(1 for g in tg if applies(g))
        return (sum(1 for a,b in rel_pairs if rel(a[key],b.get(key))) / tot) if tot else None
    r['zone_exact']=frac('destination_zone',applies=lambda g:bool(g['destination_zone']))
    world=lambda z:'/'.join((z or '').split('/')[:2])
    r['zone_area']=frac('destination_zone',rel=lambda a,b:world(a)==world(b or ''),applies=lambda g:bool(g['destination_zone']))
    r['persona_exact']=frac('persona_name',applies=lambda g:g['type']=='persona' and bool(g['persona_name']))
    r['bounty_total']=frac('bounty_total',applies=lambda g:g['type'] in('bounty','scavenge'))
    return r
if __name__=='__main__':
    src,ts,specs=sys.argv[1:4]
    rows={}
    for q in json.load(open(ts)):
        f=os.path.join(specs,q['id']+'.json')
        p=json.load(open(f)) if os.path.exists(f) else {}
        rows[q['id']]={'truth':truth(src,q['id']),'pred':p,'score':score(truth(src,q['id']),p)}
    keys=list(next(iter(rows.values()))['score'])
    print(f"{'metric':18} mean   (n)")
    summary={}
    for k in keys:
        v=[r['score'][k] for r in rows.values() if r['score'][k] is not None]
        summary[k]=sum(v)/len(v) if v else None
        print(f"{k:18} {summary[k]:.2f}  ({len(v)})" if v else f"{k:18} n/a")
    if len(sys.argv)>4: json.dump({'summary':summary,'rows':rows},open(sys.argv[4],'w'),indent=1)
