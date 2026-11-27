"""Build a blind workspace and a test set for one world.

usage:
  python3 -I prepare_blind.py <spiraldb dir> <world prefix, e.g. DS> <out dir>
                              [--titles titles.json] [--n 20] [--exclude testset.json ...]

What it does:
  1. Copies SpiralDB into <out dir>/blind/spiraldb, minus every quest template
     (and quest drop table) of the chosen world, and minus .git.
  2. Picks --n main-story quests of that world, spread evenly across its IDs,
     skipping any IDs listed in --exclude test sets. Writes <out dir>/testset.json
     and <out dir>/blind/targets.json.
  3. Writes <out dir>/blind/<world>_quest_index.json (ID -> title) when --titles
     is given, so the rebuilder can turn wiki prequest titles into quest IDs.

titles.json is {"QUEST-ID": "English title", ...}. In the cloud session it came
from the per-quest issue titles of the Revive101/spiraldb GitHub repo
("NNN · QUEST-ID · Title"). With game files, build it from the client's quest
title strings instead (see HANDOFF.md).
"""
import argparse, json, os, shutil

ap = argparse.ArgumentParser()
ap.add_argument('spiraldb'); ap.add_argument('world'); ap.add_argument('out')
ap.add_argument('--titles'); ap.add_argument('--n', type=int, default=20)
ap.add_argument('--exclude', nargs='*', default=[])
a = ap.parse_args()

w = a.world.upper()
blind = os.path.join(a.out, 'blind')
dst = os.path.join(blind, 'spiraldb')
if os.path.exists(dst):
    raise SystemExit(f'{dst} already exists; remove it first')

def skip(dirpath, names):
    out = {'.git'}
    for n in names:
        if n.startswith(f'questtemplates_{w}-') or n.lower().startswith(f'droptables_{w.lower()}-'):
            out.add(n)
    return out

shutil.copytree(a.spiraldb, dst, ignore=skip)
os.makedirs(os.path.join(blind, 'specs'), exist_ok=True)
os.makedirs(os.path.join(blind, 'wiki_pages'), exist_ok=True)

titles = json.load(open(a.titles)) if a.titles else {}
excluded = set()
for f in a.exclude:
    excluded |= {q['id'] for q in json.load(open(f))}

qdir = os.path.join(a.spiraldb, 'QuestTemplates')
main = []
for fn in sorted(os.listdir(qdir)):
    if fn.startswith(f'questtemplates_{w}-') and fn.endswith('.json'):
        d = json.load(open(os.path.join(qdir, fn)))
        qid = d['m_questName']
        if d.get('m_mainline') and qid not in excluded and (not titles or qid in titles):
            main.append(qid)
if len(main) < a.n:
    raise SystemExit(f'only {len(main)} eligible quests for {w}')
pick = [main[round(i * (len(main) - 1) / (a.n - 1))] for i in range(a.n)]
ts = [{'id': q, 'title': titles.get(q, '')} for q in pick]
json.dump(ts, open(os.path.join(a.out, 'testset.json'), 'w'), indent=1)
json.dump(ts, open(os.path.join(blind, 'targets.json'), 'w'), indent=1)
if titles:
    idx = [{'id': k, 'title': v} for k, v in sorted(titles.items()) if k.startswith(w + '-')]
    json.dump(idx, open(os.path.join(blind, f'{w.lower()}_quest_index.json'), 'w'), indent=1)
print(f'{len(main)} eligible {w} main-story quests; picked {len(pick)}; blind copy at {dst}')
