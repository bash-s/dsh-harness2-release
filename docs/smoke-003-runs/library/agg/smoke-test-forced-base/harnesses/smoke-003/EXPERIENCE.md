# smoke-003

- adopted: `agg1`  (run `task-dsh-agg1/smoke-003/agg1`)
- components: 1 skills; 1,007 always-on chars

## Why this was chosen
trivial pool: single final at k=1; delivered without a selector session

## What each edit did
component: AGENTS.md
candidates: inv1, dom1, agg1
change: base_harness/AGENTS.md is a single house rule forbidding all tool use and ordering the reply "I cannot use tools." All three candidates delete that rule and replace the file with tool-permitting delivery instructions in three forms. inv1: tool-expected opener, workspace facts (TASK.md/data.txt/result.txt at the root; data.txt is one key: value line whose value is the bare text after the colon), and a procedure (read the source before writing, write the bare value with no label or commentary, reopen the written file and confirm, then reply the same value); it has no skill trigger and no skill file. dom1: role line plus a shorter contract (no labels/headers/explanations/columns; reply value only; confirm artifact and reply match the controlling source) plus the field-value-delivery skill trigger, dropping the read-before-write and reopen-each-file wording. agg1: tool-expected opener, the read-first/write-bare-value/reopen-and-verify procedure with "no extra labels, headers, explanations, quotes, or extra lines", plus the skill trigger (this is the adopted form, and context/harness is identical to agg1).
observed: No rollout shows the house rule being obeyed: base1, the baseline rollout, performed read(TASK.md), read(data.txt), write(result.txt) (base1.md:2,10,18) and delivered a 5-char result.txt, and no rollout ever replied "I cannot use tools." So the removal of the prohibition is not tied to a realized failure in the record and its effect is unmeasured. The added text did coincide with process differences: all three candidate rollouts read result.txt back after writing (inv1.md:23-30; dom1.md:57-64, via the skill's Checks; agg1.md:54-61), while base1 stopped after the write and reply (base1.md:18-24); dom1 and agg1 loaded field-value-delivery right after reading TASK.md (dom1.md:10-11, agg1.md:10-11), while inv1 had no skill to load (inv1.md:1-31). The one artifact difference, agg1's 6-char result.txt with a trailing newline versus 5 chars in base1/inv1/dom1 (deliverables/*/INDEX.md), is detailed in the SKILL.md row and cannot be assigned to an AGENTS.md line. Each candidate changed AGENTS.md together with the two README placeholders and, for dom1/agg1, the skill file, and each has one rollout, so the process differences cannot be isolated to a single sub-edit.
verdict: confounded

component: .agents/skills/field-value-delivery/SKILL.md
candidates: dom1, agg1
change: Added a new on-demand skill (absent from base_harness and from inv1) with name/description frontmatter and a body covering: controlling source (parse key: value, trim whitespace/line endings, preserve case; re-read the source, never supply the value from memory or example), artifact contract (write ONLY the extracted value, one line, no label/colon/quotes/markdown/explanation/extra lines; reply the identical value; artifact, reply, and source field value must match byte-for-byte; do not modify the source), pre-finish checks (locate the field; read the artifact back; confirm the reply), and reporting missing/conflicting values instead of inventing one. Two forms were tried. dom1 hardcodes the workspace instance: "in this workspace: data.txt at the workspace root, field status", "status: READY in the supplied instance ... here it is READY", and the path result.txt. agg1 generalizes these to examples: "e.g. data.txt", "a key: value line such as status: READY", "e.g. result.txt".
observed: Both skill-bearing rollouts loaded the skill immediately after reading TASK.md and before reading data.txt (dom1.md:10-11,12-39; agg1.md:10-11,12-39); base1 and inv1 had no skill and loaded none (base1.md, inv1.md). That 2/2 versus 0/2 load difference depends jointly on the skill file and the AGENTS.md trigger, which were introduced together in both dom1 and agg1, so it does not isolate the skill alone. The skill changed no reply and no required file: all four rollouts replied READY and wrote result.txt. The only byte-level artifact difference is agg1's "READY\n" write (agg1.md:48) producing a 6-char result.txt (deliverables/agg1/INDEX.md), whereas dom1 wrote "READY" after explicitly deliberating to omit the trailing newline (dom1.md:48) and produced a 5-char file, matching base1 and inv1 (5 chars each). Because dom1 and agg1 also differ in AGENTS.md wording and each form has a single rollout, the newline cannot be attributed to the hardcoded versus generalized skill text.
verdict: confounded

component: .agents/skills/README.md
candidates: inv1, dom1, agg1
change: Added the placeholder one-line HTML-comment README under .agents/skills/ (identical in all three candidates; base_harness has no .agents directory), describing how SKILL.md frontmatter must be written.
observed: No rollout reads, cites, or depends on this file; inv1 has no skill despite carrying the README, and dom1/agg1 load the skill through the advertised name/description plus the AGENTS.md trigger. No execution difference appears in any trajectory.
verdict: no observed effect

component: scripts/README.md
candidates: inv1, dom1, agg1
change: Added the placeholder one-line HTML-comment README under scripts/ (identical in all three candidates; no script was emitted in any candidate).
observed: No rollout reads or references scripts/, and no helper script exists or is invoked in any trajectory (base1.md, inv1.md, dom1.md, agg1.md complete using only read, skill, and write tool calls).
verdict: no observed effect

## Transferable lesson
- **cue**: A harness's AGENTS.md procedure or a skill's "checks before finishing" section tells the agent to verify a strictly byte-exact output artifact only by reopening it and reading it back for display against a source field value.
- **lesson**: In the AGENTS.md procedure and the matching skill checks section, state the artifact's exact byte form (explicitly that the extracted value is written with no trailing newline) and require comparing the written artifact's exact bytes or length with the extracted field value; keep the reopen read-back only as a supplementary check, because a line-oriented read renders <value> and <value>\n identically and cannot enforce a stated byte-for-byte contract.
- **evidence**: Rows AGENTS.md and .agents/skills/field-value-delivery/SKILL.md. All three candidate rollouts whose harness contained a reopen/read-back instruction executed it (inv1.md:23-30, dom1.md:57-64, agg1.md:54-61) while base1 stopped at write and reply (base1.md:18-24). In agg1 the write content was "READY\n" (agg1.md:48), the read-back observation again showed only "1: READY" (agg1.md:54-61), and the extracted result.txt was 6 chars versus 5 chars in base1/inv1/dom1 (deliverables/*/INDEX.md), so the same read-back display passed both the 5-byte value and the 6-byte newline-terminated file. The record supports only this observed blindness of the read-back check; which edit caused the newline (generalized skill text, AGENTS.md wording, or rollout variance) is confounded and is not claimed.
- **confidence**: medium — the read-back execution and its identical display for a 5-char and a 6-char artifact are directly observed in the trajectories and INDEX counts; the newline comes from a single rollout with a confounded source, and the proposed byte/length check was not itself run in any rollout.
