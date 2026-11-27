# Plan: extending the Revive101 main questline past Dragonspyre

A revised version of the "Claude builds the tools, a cheap model does the bulk"
plan. Read `HANDOFF.md` first for background and the run 1 and run 2 results.

## Goal and first milestone

**End goal:** SpiralDB-format quest templates for the main story from Celestia
onward, accurate enough to load and play in Imlight.

**First milestone:** **Celestia chapter 1 playable end to end** in a local
Imlight server. Generating all ~1,800 quests is not the milestone; quests that
can't be played are not progress. Scale up only after this works.

## Principles

1. **Look up, don't guess.** Anything that exists in the client files (zone
   paths, text keys, NPC and creature IDs) comes from lookup tables built by
   scripts. The model only decides what the wiki and patterns can tell it.
2. **The model writes compact specs; a script writes templates.** Output stays
   small and the boilerplate is consistent.
3. **Measure before scaling.** Each phase ends with a gate measured by a script.
   Every number in this plan marked *estimate* gets replaced by a measured one.
4. **Scripts, not chat, for repetitive work.** The bulk run is a Python script
   calling an API with JSON output. That makes it repeatable, cheap and easy to rerun.
   Claude Code sessions are for building and debugging the tools.
5. **Game data stays local.** Client files and anything extracted from them live
   in gitignored `local-data/`. Prompts include only the slice each quest needs.

## Who does what

| Work | Tool | Why |
|---|---|---|
| Inspecting client data, writing extractors, expander, scorer, validators | Claude Code on the laptop (Pro plan; Sonnet for routine scripting, Opus for hard debugging) | Code and judgment |
| Benchmark runs | Script calling each candidate model | Same harness, comparable numbers |
| Bulk spec generation | Script calling the cheapest model that passes the benchmark (DeepSeek candidates first) | Cheap structured extraction |
| Failed or ambiguous quests | Script re-run with a stronger model, then Claude Code for what's left | Pay more only where needed |
| Play-testing and spot checks | You, with Claude Code helping to diagnose failures | Only a person can confirm a quest is playable |

## Phase 0: Check the inputs (1–2 sessions)

Nothing here generates quests. It confirms what the later phases can rely on.

1. **Inventory the client data** with Imcodec (in Imlight's `submodule/`) and
   Revive101's Arcane/Imview tools. For each, record yes, no or partial, and where it is:
   - every zone path, including numbered interiors and dungeon rooms
   - language files mapping text keys (`QuestTitle_…`, `WizQst…_…`) to English
   - NPC and creature templates with their IDs and display names
   - where NPCs and mobs are placed in each zone (may be server-side only)
   - anything that links quest IDs (`DS-ACAD-C01-001`) to title keys (probably server-side only)

   Write the findings to `notes/client-data-inventory.md`, describing what is
   there without copying game text.
2. **Check what Imlight needs for a new world** beyond quest templates: SpiralDB
   folders (ZoneTransfer, NpcInventory, DropTables, …), spawn and encounter data,
   and any Celestia mechanics it doesn't support yet. Record what is missing for
   Celestia.
3. **Check the bulk-model candidates:** current DeepSeek model names, prices,
   off-peak discount hours (from DeepSeek's own pricing page) and data-retention
   terms. Add one or two alternatives, such as a mid-size open model on
   OpenRouter or RunPod, so the benchmark has a real comparison.
4. **Ask the SpiralDB maintainers** whether they want drafts for worlds they
   haven't captured, and in what form. Their answer may change the output format.

**Gate:** you know which lookup tables are possible and what non-quest data
Celestia needs. If zone paths or text keys aren't in the client, revise the
plan before Phase 1.

## Phase 1: Build the lookup tables (2–4 sessions)

Scripts in `tools/extract/` write to `local-data/lookups/`:

- `zones.json`: all zone paths, grouped by world and area
- `text_keys.json`: English string to key, for quest titles, goal text and NPC names
- `entities.json`: NPC persona IDs and creature IDs with display names, plus
  zone if the client has it

**Check them against Arc 1**, where SpiralDB gives the right answers. Write a script
that measures what share of SpiralDB's references are found in the tables:

| Check | Target |
|---|---|
| Destination zones in Arc 1 templates found in `zones.json` | ≥ 98% |
| Arc 1 `m_questTitle` keys that resolve to an English title | ≥ 98% |
| Arc 1 persona names found in `entities.json` | ≥ 95% |

**Gate:** targets met, or the gaps are understood and listed. A table that
misses Arc 1 references will miss later-world ones too.

## Phase 2: Benchmark harness and run 3 (2–3 sessions)

1. **Extend the scorer** (`tools/ds_score.py`) with:
   - title key exact (`m_questTitle`)
   - goal order (sequence match, not just the set of goals)
   - unknown-ID rate: zones, keys or personas not in the lookup tables, which
     means the model made them up
2. **Write `tools/run_benchmark.py`:** for each test quest, build a prompt from
   the rules in `prompts/blind_rebuild.md`, the wiki page, a few reference
   templates and **only the relevant slice** of the lookup tables (that area's
   zones, the candidate title keys for the quest name, the area's NPCs). Call any
   Anthropic- or OpenAI-compatible endpoint with JSON output, validate the
   result against the spec schema and record tokens, time and cost for each quest.
3. **Run 3:** a fresh set of 20 Dragonspyre quests (`prepare_blind.py --exclude`
   runs 1 and 2), the same harness, 3–4 models: a Claude model as the reference,
   plus the DeepSeek and open-model candidates.

**Gate:** pick the cheapest model that meets all of these. Run 2 numbers are
shown for comparison.

| Metric | Run 2 (Claude, no lookups) | Target |
|---|---|---|
| Every goal type in a quest right | 85% | ≥ 90% |
| Exact zone path | 62% | ≥ 85% |
| Title key exact | not possible | ≥ 90% |
| Persona ID exact | 95% | ≥ 95% |
| Unknown-ID rate | n/a | ≤ 2% |

If no cheap model passes, improve the prompt or retrieval and rerun once. Then
fall back to a hybrid: the cheap model drafts, a stronger model checks.

## Phase 3: The expander (the longest phase: plan on weeks, not days)

`tools/expand_spec.py` turns a compact spec into a full SpiralDB template.
The current spec format is too thin for this: it has no goal chaining
(which goal unlocks which), dialogue entries, results (drop tables, teleports,
dynamods, mission doors) or hand-in data. So:

1. **Extend the spec format**, based on what Arc 1 templates actually use.
   Keep it as small as possible; anything a rule can derive stays out of the spec.
2. **Write the reverse script too:** `tools/compress_template.py` turns a
   real template into a spec.
3. **Round-trip test, no LLM involved:** compress every Arc 1 template to a spec,
   expand it again and diff against the original. This measures the expander
   on more than 900 real quests for free, and shows which fields the spec is missing.

**Gate:**
- the round trip reproduces ≥ 95% of fields across Arc 1
- 100% of expanded templates pass SpiralDB's `scripts/validate.py`
- a sample of expanded Arc 1 quests load and work in Imlight exactly like the originals

## Phase 4: Vertical slice, Celestia chapter 1 (1–2 weeks)

1. Fetch the chapter's wiki pages (`fetch_fandom.py`, category `Celestia Quests`)
   and build its quest list and prerequisites.
2. Generate specs with the model chosen in Phase 2, then expand them.
3. Run the checks: schema validation, `reach.py` prerequisite check, unknown-ID check.
4. Fill in the non-quest data from Phase 0 that this chapter needs (zone
   transfers, NPC shops, drop tables, spawns), or record exactly what is
   blocked and why.
5. Play the chapter start to finish on a fresh character in local Imlight.
   Log every failure with its cause: spec, expander, missing data or an
   Imlight feature.

**Gate:** chapter 1 is playable end to end, or every blocker is listed with an
owner (this project, SpiralDB or Imlight). Feed what you learn back into the
prompt, spec format and expander before scaling.

## Phase 5: Scale up, one world at a time

For each world, chapter by chapter:

1. Batch-generate specs with the script, during discounted hours if the
   provider has them.
2. Run the automatic checks. Re-run failures with a stronger model; escalate what
   still fails to a Claude Code session.
3. Spot-check about 10% of quests by hand against the wiki, plus every quest
   that touches a dungeon door or another feature Imlight doesn't support.
4. Play-test the main path of each world before moving to the next.

Track the escalation rate per chapter. Don't assume it: run 2's error rates
suggest it will start well above 5% and fall as the rules improve.

## Cost and time

| Phase | Model spend | Time (part-time) | Basis |
|---|---|---|---|
| 0–1 | Pro plan only | 1–2 weeks | estimate |
| 2 | under $5 for 3–4 models × 20 quests | a few sessions | estimate; run 2 used about 155K Claude tokens for 20 quests |
| 3 | Pro plan only | 2–4 weeks | estimate; the hardest phase |
| 4 | under $1 | 1–2 weeks, mostly play-testing | estimate |
| 5 | a few dollars to the low teens for all quests on a DeepSeek-class model | weeks per arc, limited by review and play-testing | estimate; replace with Phase 2's measured cost per quest |

Model spend isn't the constraint. Your time, Pro usage limits during tool
building, and play-testing are.

## Risks

| Risk | Effect | What to do |
|---|---|---|
| Zone paths or text keys not in the client | Exact-ID accuracy stays near run 2 levels | Found in Phase 0; replan before building |
| NPC and mob placement is server-only | Quests reference NPCs and mobs with nowhere to spawn | List it as a blocker in Phase 4; may need SpiralDB or Imlight work |
| Imlight lacks later-world mechanics | Quests load but can't be completed | Record per chapter; report upstream |
| Wiki gaps or errors (counts, missing prequests) | Wrong counts and broken chains | `reach.py`, spot checks, stronger-model escalation |
| Cheap model misses the benchmark targets | Savings lost to review time | Hybrid draft and check, or a stronger model for the hard areas only |
| Game data sent to third-party APIs | Privacy and terms exposure | Send only the slice each prompt needs; check provider data terms |
| KingsIsle IP | Legal grey area for private servers | Store keys, not copied dialogue; never commit game files |

## Changes from the earlier draft

- **Milestone:** one playable chapter first, not 1,800 generated quests.
- **Phase 0 added:** check what the client holds and what Imlight needs before
  building on assumptions.
- **Lookup tables checked against Arc 1** before anyone relies on them.
- **Scorer extended** so the text-key gate can be measured at all.
- **Bulk work runs as scripts** against model APIs, not Claude Code sessions
  pointed at another provider.
- **Expander scoped as the hard part,** with a free round-trip test on Arc 1.
- **Non-quest world data and Imlight support** are in scope.
- **Escalation rate and costs** are measured, not assumed; prices and
  off-peak hours are checked at the source.
