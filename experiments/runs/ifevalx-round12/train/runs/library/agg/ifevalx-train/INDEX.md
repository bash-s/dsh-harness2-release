# Library — ifevalx-train

Each entry is an earlier task in THIS domain whose harness was chosen, stored with its FULL component tree and why it was picked. Browse this index, then open the entries that look relevant to the matter in front of you.

## `harnesses/xtr-02/`
- harness: `harnesses/xtr-02/harness/` — 1 skills; 1,301 always-on chars
- why:     `harnesses/xtr-02/EXPERIENCE.md`
- cue:     A task pairs a global style rule on the whole response (all lowercase, a banned character) with a required literal string (closing or opening phrase, title, keyword) whose prompt-spelled form violates that style rule, and the base run can finish by treating its own failing self-check as an acceptable "conflict".

## `harnesses/xtr-09/`
- harness: `harnesses/xtr-09/harness/` — 1 skills; 2,005 always-on chars
- why:     `harnesses/xtr-09/EXPERIENCE.md`
- cue:     Two explicit output requirements collide on the same text -- a required literal or prefix sits under a global style rule (case, punctuation, an all-caps limit), or a required opening word shares its paragraph block with a required section marker -- and the base run resolves the clash by preserving the prompt's spelling at the cost of the other requirement or by declaring the task impossible.

## `harnesses/xtr-10/`
- harness: `harnesses/xtr-10/harness/` — 1 skills; 2,153 always-on chars
- why:     `harnesses/xtr-10/EXPERIENCE.md`
- cue:     A task constrains the deliverable's exact text and one required literal as printed in the prompt carries a template artifact that collides with another stated constraint (e.g. a closing phrase printed with a doubled sentence period while the whole response must be wrapped in quotation marks, or a required opening word inside an all-lower-case response), and the harness only gives a generic instruction to verify mechanically.

## `harnesses/xtr-16/`
- harness: `harnesses/xtr-16/harness/` — 1 skills; 1,992 always-on chars
- why:     `harnesses/xtr-16/EXPERIENCE.md`
- cue:     A constrained-writing task pairs a global style limit with a required literal string that the limit's exact mechanical test marks as violating, and the harness leaves the solver to verify itself; the solver's ad-hoc check uses a looser heuristic and can talk itself into exempting the required literal.

## `harnesses/xtr-19/`
- harness: `harnesses/xtr-19/harness/` — 1 skills; 2,283 always-on chars
- why:     `harnesses/xtr-19/EXPERIENCE.md`
- cue:     when a task requires a literal string whose prompt spelling collides with a global output rule (required case, punctuation or quoting), so that a solver's own verification can detect the violation yet rationalize shipping it anyway.

## `harnesses/xtr-34/`
- harness: `harnesses/xtr-34/harness/` — 1 skills; 2,271 always-on chars
- why:     `harnesses/xtr-34/EXPERIENCE.md`
- cue:     A task whose deliverable is response text judged against many interacting mechanical constraints, where a global style rule (an all-caps limit, all-lowercase, a forbidden character) appears to conflict with a literal the prompt itself mandates, and the agent is expected to verify the saved file before replying.

## `harnesses/xtr-38/`
- harness: `harnesses/xtr-38/harness/` — 1 skills; 2,458 always-on chars
- why:     `harnesses/xtr-38/EXPERIENCE.md`
- cue:     A deliverable is judged by exact mechanical constraints on its text (required literals, forbidden strings, token or character counts), and the harness leaves pre-submission verification to the agent's own ad-hoc inspection.

## `harnesses/xtr-40/`
- harness: `harnesses/xtr-40/harness/` — 1 skills; 2,638 always-on chars
- why:     `harnesses/xtr-40/EXPERIENCE.md`
- cue:     A writing task puts a global style limit on the whole response and also requires a literal string that itself trips that limit (a postscript prefix under an all-caps cap, a closing phrase under an all-lowercase rule), and the agent is expected to verify its own delivered file before finishing.
