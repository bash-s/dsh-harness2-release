# xtr-19

- adopted: `agg1`  (run `task-dsh-agg1/xtr-19/agg1`)
- components: 1 skills; 2,283 always-on chars

## Why this was chosen
trivial pool: single final at k=1; delivered without a selector session; adoption gate: xtr-27: candidate ACCEPTED; xtr-25: candidate ACCEPTED; xtr-28: candidate ACCEPTED

## What each edit did
component: AGENTS.md
candidates: dom1, inv1, agg1
change: Base had only a generic "verify before your final answer" paragraph plus a sentence about the first whitespace-delimited token. Every candidate added a trigger paragraph naming the `constrained-writing` skill and its exact checker command (`python .agents/skills/constrained-writing/scripts/check_constraints.py answer.md`), with every FAIL declared an unmet requirement to fix and re-run to exit 0 and never rationalized; added a "satisfy all explicit constraints at once" paragraph saying a required literal takes the task's own case, punctuation and placement rules, with the explicit all-lowercase target `That is all you need!.` -> `that is all you need!` (template period dropped, phrase last); and sharpened the paragraph-opening rule to the exact first whitespace-delimited token of its `\n\n` block with no heading/title/section marker before it and bullets on single newlines inside one block. dom1's form omitted the explicit target example and several trigger families; inv1's trigger was shorter; agg1 merged the broad trigger, the explicit example, and the block/bullet rule.
observed: base1 (no such text) spotted the all-lowercase/closing-phrase clash (lines 25-37), its hand-written PowerShell check printed `uppercase chars: 1`, `uppercase positions: 696` (lines 93-94), it concluded "Uppercase only final phrase T. That's the unavoidable conflict... Keep." (lines 107-111), shipped (lines 119-139) and was REJECTED on change_case:english_lowercase. In dom1 the agent applied the lowercase closing target from AGENTS.md at line 25 before even loading the skill (line 35); in agg1 it rejected the capital at line 23 ("AGENTS says ... required closing phrase delivered lowercase") before loading the skill (line 113); inv1 followed the trigger and loaded the skill at lines 16-17. All three delivered `that is all you need!` and were ACCEPTED. The paragraph-opening sharpening produced no divergence: base1, dom1, inv1 and agg1 all already opened paragraph 1 with bare `glass`. Verdict is confounded because every candidate changed AGENTS.md together with a new SKILL.md and checker, and each candidate has a single rollout.
verdict: confounded

component: .agents/skills/constrained-writing/SKILL.md
candidates: dom1, inv1, agg1
change: Base had no `.agents/skills` tree; all three candidates added this new on-demand skill. dom1's form: constraint -> exact test -> target ledger, counting rules (paragraphs as literal `\n\n` blocks, LF line endings, bullets matching `^\s*\*\s+\S` inside one block, distinct placeholders, banned keywords as whole word AND substring, whitespace word counts), a clash-resolution section stating the global lowercase rule applies to the required closing phrase with target `that is all you need!`, title placement after `glass`, artifact contract, "This workspace's verified layout", and all-PASS/exit-0 verify rules. inv1's form: condensed/restructured, adds an explicit title-placement line and a general closing-phrase-with-its-own-punctuation line, drops the all-caps-limit, sections, postscript and quote-wrapper families. agg1 merges dom1's layout and families with inv1's added lines plus the all-caps/postscript/quote-wrapper resolutions.
observed: dom1 loaded the skill at line 35 and its lines 67 and 76-77 supplied the lowercase target; inv1 loaded it at line 17 and its lines 50-51 and 60 supplied the target; agg1 loaded it at line 113 (after already deciding from AGENTS.md at line 23) and its lines 148 and 159 supplied the same target. Each then drafted the closing phrase lowercase, ran the checker to all-PASS (dom1 lines 190-230, inv1 lines 191-230, agg1 lines 221-261) and was ACCEPTED. No candidate rollout ran without the skill, and no rollout shows any difference between dom1's and inv1's forms; the families that differ (sections, postscript, all-caps limit, quote wrapper, markdown highlights) do not occur in this task. Confounded with AGENTS.md and the checker.
verdict: confounded

component: .agents/skills/constrained-writing/scripts/check_constraints.py
candidates: dom1, inv1, agg1
change: Base had no bundled checker (base1 hand-wrote a PowerShell check). All three candidates added this script, which parses TASK.md into rules, prints PASS/FAIL per rule, and exits 0 only when every rule passes (1 on failure, 2 on missing input or no recognized rule). dom1 and agg1 carry the rich superset form: "less than N words" tested under both whitespace-token and alphanumeric-word counts, sections markers, postscript prefix, capital-word frequency, quote wrapper, markdown highlights, CR/LF line-ending check, and a strict bullet raw-line check. inv1 carries a reduced form: generic max_words relation, core constraint families only, no sections/postscript/caps/quotes/highlights/line-ending checks, simplified bullet counting.
observed: base1's self-check printed `uppercase chars: 1` yet treated it as acceptable and shipped (lines 93-94, 107-111). In dom1 (lines 190-230), inv1 (lines 191-230) and agg1 (lines 221-261) the checker printed `PASS lowercase: no uppercase letters` and `PASS end_phrase: target 'that is all you need!'` with exit 0, and all were ACCEPTED. In every candidate the checker was run only after the draft already contained the lowercase target, so no candidate rollout shows it catching a violation; the only demonstration that it fails base1's answer is the harness authors' replay (decisions/agg1.md line 3). The extra dom1/agg1 rules were inactive on this task and produced no difference versus inv1's reduced checker. Confounded with AGENTS.md and SKILL.md.
verdict: confounded

component: scripts/README.md
candidates: dom1, inv1, agg1
change: Comment-only scaffold hint ("run as `python scripts/<name>.py`"), identical in all three candidate harnesses and absent from the base_harness snapshot.
observed: Never read, cited or modified in any of the four rollouts; no behavioral or artifact difference.
verdict: no observed effect

component: .agents/skills/README.md
candidates: dom1, inv1, agg1
change: Comment-only scaffold hint (SKILL.md needs `name` and `description` frontmatter), identical in all three candidate harnesses and absent from the base_harness snapshot.
observed: Never read, cited or modified in any of the four rollouts; no behavioral or artifact difference.
verdict: no observed effect

## Transferable lesson
- **cue**: when a task requires a literal string whose prompt spelling collides with a global output rule (required case, punctuation or quoting), so that a solver's own verification can detect the violation yet rationalize shipping it anyway.
- **lesson**: In the harness's instruction file (AGENTS.md), state the transformed target for the conflicting literal (apply the task's case and punctuation rules to the literal itself and drop the prompt template's extra trailing period) and make the bundled deterministic checker (check_constraints.py) test that exact target and exit nonzero on any FAIL; declare every FAIL line a blocker that must be fixed and re-run to exit 0 before replying, never rationalized as an unavoidable conflict.
- **evidence**: The AGENTS.md, SKILL.md and check_constraints.py rows (all confounded). Execution contrast: base1's own check printed `uppercase chars: 1` (lines 93-94), the agent called it "the unavoidable conflict... Keep" (lines 107-111) and shipped -> REJECTED; dom1, inv1 and agg1, each carrying the explicit transformed target in AGENTS.md/SKILL.md plus the bundled checker, delivered `that is all you need!` with checker all-PASS -> ACCEPTED 10/10.
- **confidence**: medium -- three independent candidates all flipped REJECTED to ACCEPTED with the same resolution and the same base failure mode, but every candidate changed instruction text, skill and checker together, so no single component is isolated and each candidate ran once.
