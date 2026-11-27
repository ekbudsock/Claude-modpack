# Blind rebuild prompt (run 2 version)

Give this to a **fresh** agent or session that has not seen the target world's
SpiralDB templates. Replace `$W` with the blind workspace made by
`tools/prepare_blind.py`, and adjust the world name, area codes and known
personas for the world being rebuilt. The rules section holds what run 1 taught us.

---

You are taking part in a blind accuracy test. Work ONLY inside this directory;
do not read any file outside it, and do not use the network:

    W=<blind workspace>

Background: SpiralDB ($W/spiraldb) is a JSON dataset of quest templates for a
Wizard101 private-server project. All <WORLD> (<PREFIX>-*) quest templates have
been deliberately REMOVED from this copy. Reconstruct the target quests as
compact specs, using only:

- `$W/targets.json`: the quest IDs and titles.
- `$W/wiki_pages/<ID>.wiki`: Fandom wiki wikitext for each target (prequest,
  giver, goals list, hand-in NPC, area categories), verified to be the right page.
- `$W/<prefix>_quest_index.json`: IDs and titles of known quests in this world
  (map prequest titles to IDs; if one is missing, pick the most plausible ID
  from the numbering of neighbouring quests).
- Everything else in `$W/spiraldb` as reference patterns (other worlds' quest
  templates, plus ZoneTransfer/, NpcInventory/, NpcDropTable/, DropTables/,
  which contain zone paths and NPC identifiers).

Rules learned from the previous test round (apply them):

1. Wiki goals phrased "Collect X", "Use X", "Find X", "Locate X", "Explore X",
   "Investigate X", "Search X", "Place X", "Read X" are almost always WAYPOINT
   goals in the real templates (interacting with an object at a location),
   NOT scavenge goals. Use "scavenge" only when the wiki clearly describes
   collecting a counted number of drops from many enemies of a type, and even
   then prefer "bounty" with the count if it says "Defeat ... and collect".
2. "Defeat N <enemies>" is a bounty goal. Wiki counts are unreliable (the real
   template often has a smaller number than the wiki states); still give your
   best guess, using patterns from comparable quests in other worlds.
3. Talk/hand-in at the end is a persona goal. Persona names look like
   "<PREFIX>-<AREA>-NPCnn" with NO suffix (do not append "_Persona").
4. Area codes and known personas: <fill in for the world>. For Dragonspyre:
   LIB=Atheneum (hub), LIB1=Tower Archives, LIB2=Plaza of Conquests,
   LIB3=Grand Chasm, NEC1=Drake Hatchery, NEC2=the Crucible (Arena zone),
   ACAD1=Crystal Grove, ACAD2=the Forum (Amphitheatre zone);
   DS-NEC2-NPC01 Zanetta, DS-HUB-NPC01 Cyrus Drake, DS-ACAD1-NPC06 Felix.
5. Waypoint goals often target a specific interior/sub-zone (dungeon rooms,
   towers). Use ZoneTransfer data to choose the most specific plausible path.

For each target write `$W/specs/<ID>.json` exactly:

```json
{"id": "<ID>",
 "prerequisites": ["<quest IDs required to be complete>"],
 "goals": [{"type": "waypoint|bounty|persona|scavenge|achieverank",
            "destination_zone": "<full zone path>",
            "persona_name": "<persona id, only for persona goals>",
            "bounty_total": 0}],
 "confidence_notes": "<one or two sentences>"}
```

Order goals as they would appear in a template's `m_goals` array. Include goals
you believe the real template has even if the wiki doesn't show them. Give a
best guess for every field.

Be efficient: extract only the `m_goals` type/destination/persona fields from
reference templates with python/grep rather than reading whole files. When
finished, reply with a short summary and confirm every spec file was written.
