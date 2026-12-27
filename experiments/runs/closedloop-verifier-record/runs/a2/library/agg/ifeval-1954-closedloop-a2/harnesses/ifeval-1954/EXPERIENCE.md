# ifeval-1954

- adopted: `agg1`  (run `task-dsh-agg1/ifeval-1954/agg1`)
- components: 1 skills; 399 always-on chars

## Why this was chosen
trivial pool: single final at k=1; delivered without a selector session

## What each edit did
component: AGENTS.md
candidates: inv1, dom1, agg1
change: Added a second, always-on paragraph to the one-line base instruction so tasks with literal format constraints trigger an on-demand skill. inv1 and agg1 name the `format-constraints` skill and require running its checker on the written file; dom1 names `literal-format-constraints` and additionally states the rule inline ("Summary of ...", never "Summary: ..."; one blank line with LF, no CR; only the requested response in the file).
observed: base1 (no trigger and no skill in its harness) read TASK.md and went straight to drafting (base1.md 5-30), never loaded anything, explicitly decided `Summary:` satisfied "starts with the word Summary" (base1.md 27), and its artifact was REJECTED on length_constraints:nth_paragraph_first_word. All three candidates load the skill on the assistant step immediately after reading TASK.md (inv1.md 14-15, dom1.md 14-15, agg1.md 14-15), with the thinking restating the trigger condition. The short-pointer form (inv1, agg1) and dom1's long inline form both produced a bare-token `Summary` artifact and ACCEPTED, so the extra inline prose showed no incremental effect. Because every candidate added the skill and checker together with the trigger, and no run contains the skill without the trigger, the trigger's marginal contribution to acceptance is confounded with the skill that carries the rule.
verdict: confounded

component: .agents/skills/format-constraints/SKILL.md
candidates: inv1, agg1
change: New on-demand skill (absent from base) for written deliverables under literal format constraints. inv1's form gives the procedure (write only the response to the named file; compose against every counted constraint; run the bundled checker before finishing) and the exact-literal rules (a required first/last word must be the ENTIRE whitespace token, so `Summary:`, `**Summary**`, `# Summary` fail; paragraphs separated by one blank line = literal `\n\n`, LF only; counts literal on the final file). agg1's form is the same payload merged with dom1's constraint-extraction checklist, two-readings guidance and deliverable contract.
observed: The divergence sits exactly on the point base1 got wrong. base1 had no rule and its plan endorsed `Summary:` (base1.md 27). inv1 loads the skill (inv1.md 14-15), then its plan states "Last starts with 'Summary ' (bare word followed by space)" and "Use 'Summary Poppy seeds...'" (inv1.md 65-67), and it delivers a bare-token `Summary` (deliverables/inv1/workspace__answer.md.txt line 13), ACCEPTED. agg1 loads the skill (agg1.md 14-15), then its plan rejects the colon: '"Summary: ..." would fail' (agg1.md 79), delivers `Summary The uses ...` (deliverables/agg1/workspace__answer.md.txt line 13), ACCEPTED. agg1's longer merged body produced no execution difference from inv1's shorter form. The skill was loaded together with trigger and checker, but in inv1/agg1 the AGENTS.md pointer carries no rule, so the bare-token rule applied in the trajectory comes from this skill body.
verdict: helped

component: .agents/skills/literal-format-constraints/SKILL.md
candidates: dom1
change: dom1's separately named version of the same on-demand skill: constraint extraction, "Word anchors are exact tokens" with `Summary:` explicitly not matching, paragraph mechanics (LF, no CR, one blank line), deliverable contract, and a self-check command pointing at its own checker. Same rule content as the format-constraints skill, under a different directory name and with extra self-check prose.
observed: Loaded the step after TASK.md (dom1.md 14-15); the plan then says "Ensure first token exactly Summary" (dom1.md 107) and writes `Summary of the uses ...` (dom1.md 112, 127); ACCEPTED. Artifact-level outcome is identical to inv1's and agg1's format-constraints skill. However, dom1's AGENTS.md also states the same bare-token rule inline, so dom1's acceptance cannot be attributed to this file rather than the always-on rule.
verdict: confounded

component: .agents/skills/format-constraints/scripts/check_format.py
candidates: inv1, agg1
change: New deterministic checker. inv1's form: argparse flags for paragraphs, sentences, words, first/last word, last-paragraph-first-word, nth-paragraph-first-word and blank-line-separated; splits on literal `\n\n`, flags CR, triple newline and edge blank lines, prints the observed token, exits non-zero on failure (no min/max words flags and no punctuation hint). agg1's form keeps that and adds min/max words flags, dom1's attached-punctuation diagnostic and a BOM-safe read.
observed: base1's hand-rolled check split with a regex and printed only 35-character prefixes (base1.md 37-45), saw `Summary: Poppy seeds are primarily` and passed the artifact, which was REJECTED. In the candidates the checker only ever ran on already-correct files and printed PASS on the first run: inv1.md 85-88 (its 6-to-7 paragraph fix happened earlier, inv1.md 76-78, before the checker was invoked) and agg1.md 114-117. It never failed and never changed a delivered file, so no execution difference is attributable to it in these rollouts. The punctuation-attached diagnostic path that decisions/agg1.md says dom1 exercised does not appear in dom1.md 118-130 (only PASS lines). Offline the merged script does reject base1's text and accept inv1's/dom1's (decisions/agg1.md 3), but that was not a solver run.
verdict: no observed effect

component: .agents/skills/literal-format-constraints/scripts/check_format.py
candidates: dom1
change: dom1's own deterministic checker with `--paragraphs`, `--nth`, `--first-word`, `--last-word`, `--min-words`, `--max-words`; splits on literal `\n\n`, flags CR, prints PASS/FAIL with the observed token and an attached-punctuation hint.
observed: Ran twice in dom1 (dom1.md 118-130 and 135-147); both runs reported all PASS (7 paragraphs; paragraph 7 first word 'Summary'). The only file change between the runs was a wording fix "beverages and beverages mixes" -> "beverage mixes" (dom1.md 133), unrelated to formatting, and the second run again passed everything. It never failed or altered the deliverable; the ACCEPTED artifact was already correct.
verdict: no observed effect

component: .agents/skills/README.md, scripts/README.md
candidates: inv1, dom1, agg1
change: Template comments only (c6: where skills go, c7: where scripts go), identical in all candidate harnesses and in the adopted harness; no task or output guidance.
observed: No rollout reads or mentions either README; artifacts and behavior are unaffected.
verdict: no observed effect

## Transferable lesson
- **cue**: A task's deliverable is a text file graded by mechanical literal checks on the exact characters and tokens (required paragraph/sentence/word counts, a required opening/closing word in a specified paragraph, exact separators), so an agent's intuitive reading of the constraint and a loose, truncated self-check can both confirm a failing artifact.
- **lesson**: In the on-demand skill for literal format constraints (`.agents/skills/<name>/SKILL.md`), state the token-level acceptance rules in the body before the drafting procedure -- a required first/last word must be the ENTIRE whitespace-delimited token, so attached punctuation or markup (`Summary:`, `**Summary**`) makes it a different token and fails; blocks are split on literal blank lines (`\n\n`) with LF endings; counts are literal on the final file -- and have the skill's procedure finish by running its deterministic checker script (`.agents/skills/<name>/scripts/check_format.py`) that reads the written file from disk and prints the observed first/last token and count verbatim; name that skill in AGENTS.md so it is opened before the answer is composed.
- **evidence**: Skill row for `.agents/skills/format-constraints/SKILL.md` (helped): base1 reasoned `Summary:` starts with the word Summary (base1.md 27) and its 35-char-prefix PowerShell check accepted it (base1.md 37-45), giving REJECTED on length_constraints:nth_paragraph_first_word, while inv1.md 65-67 and agg1.md 79 apply the skill's bare-token rule after loading it at 14-15 and deliver a bare `Summary` -> ACCEPTED. dom1's literal-format-constraints skill row is confounded by its inline AGENTS rule. The checker rows show no observed effect in the rollouts (all PASS on first run; inv1's paragraph fix precedes the checker at inv1.md 76-85; dom1's post-check edit is a wording typo at dom1.md 133), so the demonstrated gain is the skill's rule applied while composing, with the checker an unexercised safety net justified by base1's failure mode. The AGENTS.md trigger row is confounded (the skill was never present without it).
- **confidence**: medium -- the artifact contrast (base1's `Summary:` REJECTED vs three candidates' bare `Summary` ACCEPTED) and the diverging reasoning are direct, but every candidate bundled trigger+skill+checker, only one base rollout exists, checker failures were never exercised, and dom1's inline rule duplicates the skill content.
