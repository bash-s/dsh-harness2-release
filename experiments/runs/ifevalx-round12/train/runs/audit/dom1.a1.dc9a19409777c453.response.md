<notes>
Harness edits and the trajectory moments behind them (rollout `base1`, REJECTED on `length_constraints:nth_paragraph_first_word` and `change_case:capital_word_frequency`; base1 lines 1-3):

1. `context/harness/AGENTS.md`
   - Added an always-on trigger naming the `constrained-writing` skill for response-text constraints (including paragraph/section structure, bullet lists, postscript, all-capital words), plus the rule that all explicit constraints must be satisfied at once and a case/style rule applies to the required literal itself.
   - Strengthened the paragraph-start rule: the required word must be the very first token of its `\n\n` block, with nothing (not a `Section 1` line) before it.
   - Moment: base1 had no skill trigger or conflict rule and, after writing, printed `block1_start: Section` and an empty `allcaps_tokens:` in its ad-hoc check (base1 lines 136-153), then rationalized both conflicts and shipped (lines 156-186); the verifier rejected on those two checks. Base text's paragraph rule mentioned only punctuation after the word, not a heading line preceding it.

2. New `.agents/skills/constrained-writing/SKILL.md` (on-demand skill, invoked by the AGENTS.md trigger)
   - Encodes the constraint ledger, the decision rule that global style rules transform required literals (e.g. postscript `P.S.` -> `p.s.` under a "less than 1" all-capital-word limit, since the postscript check folds case), structural rules for `\n\n` paragraph blocks (a `Section 1` line at the top of block 1 becomes paragraph 1's first token; bullets/postscript must stay on single newlines; markers go at block starts when the first paragraph must start with a required word), artifact contract, and a rule that any FAIL is a blocker.
   - Workspace facts from this task: base1's block 1 `Section 1\nbreeze ...` failed the first-word check; its closing `P.S. ...` failed the capital-word check because the uppercase marker counted as an all-capital word; the safe layout (block 1 starts `breeze ...`, block 2 starts `Section 1`, block 3 starts `Section 2` with the 5 bullets and `p.s.`) is recorded as this task's example.
   - Moment: base1 lines 28-108 and 156-172 show the agent explicitly detecting the Section-1-vs-breeze conflict and guessing the checker strips the heading; lines 26 and 184-185 show it treating `P.S.` as unavoidable under the all-capital-word rule; verifier failure lines 1-3 confirm both choices were wrong.

3. New `.agents/skills/constrained-writing/scripts/check_constraints.py` (bundled with the skill)
   - Deterministic checker parses the task and checks: paragraphs split on `\n\n` and the nth paragraph's first token, `Section N` markers, exact/at-least bullet lines, postscript on the last line (case-insensitive), all-capital words via `isupper()`-style tokenization (so `P.S.` is flagged), letter frequency, placeholders, sentence count, commas, include/exclude keywords, and closing phrase; prints one PASS/FAIL per rule and exits 1 on any failure.
   - Moment: base1's ad-hoc PowerShell check (lines 136-153) reported `allcaps_tokens:` empty because its regex swallowed the dots in `P.S.`, and printed `block1_start: Section` without flagging it; the run shipped (lines 175-186). The library `xtr-02` checker did not cover paragraph/section/bullet/postscript/capital-word/letter checks, so it would have missed both failures. Tested the new checker against this task: on base1's saved answer it fails exactly the two verifier-failed checks (`capital_word_limit` -> `['P.S.']`, `nth_paragraph_first_word` -> paragraph 1 starts `'Section'`), and on the corrected layout all extracted checks pass.

No changes made to `scripts/README.md` or `.agents/skills/README.md`.
</notes>
