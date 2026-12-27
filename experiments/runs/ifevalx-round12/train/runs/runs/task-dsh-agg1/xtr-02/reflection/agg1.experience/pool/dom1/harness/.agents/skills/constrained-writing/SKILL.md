---
name: constrained-writing
description: Use when the deliverable is a written response that must satisfy many explicit constraints at once (required/forbidden keywords, all-lower-case, forbidden commas, sentence/word counts, required opening or closing phrases, placeholders, wrapped title). Covers building a constraint ledger, resolving conflicts between global style rules and required literal strings, and mechanically verifying the saved file.
---

# Constrained writing

## Analytic move: turn every constraint into a mechanical test
Read the task once and write a ledger with one row per explicit constraint:
constraint -> exact test -> target value.

Cover every family that appears:
- lexical include (keywords, a word repeated N times) -> whole-word occurrence count
- lexical exclude (banned keywords) -> count must be 0
- typographic: case (all lowercase = zero uppercase characters), forbidden characters (e.g. no comma), required English
- length: sentence count, word count
- structure: wrapped title (e.g. `<<...>>`), placeholders `[...]`, required opening word, required closing phrase, position of these elements
- deliverable: exact file name the task names

## Decision rule: global style rules apply to required literals too
- A global rule (all lowercase, no commas) governs the ENTIRE response, including any phrase, title, keyword or placeholder the task requires. Transform the literal to comply; never carve out an exception for it. Example: a required closing phrase `Thanks for reading.` under an all-lower-case rule is delivered as `thanks for reading.`.
- A required closing phrase is the phrase text itself, not the prompt's surrounding sentence punctuation. The prompt writes `Finish your response with this exact phrase Thanks for reading..` = phrase `Thanks for reading.` plus the prompt's own final period, so there is ONE terminal period, not two.
- If two constraints look mutually exclusive, keep both by transforming the literal (lowercase it, remove a banned character from it). Do not drop a constraint, do not declare the task impossible, and do not keep capitals "because the prompt capitalized it".
- Forbidden words: test them case-insensitively as WHOLE WORDS and as SUBSTRINGS. Avoid words that merely contain one (e.g. `reminds` contains `mind`; `wasteland` contains `was`; `class` does not but `classic` contains `ass`). Check the required closing/opening literal, the title and every placeholder against the forbidden list too.
- Count sentences as terminal-punctuation groups (`[.!?]+` before whitespace or end), not as raw dot characters; `..` is one group. Aim above the minimum so edge counting cannot fail.
- Count words as whitespace-delimited tokens including the title, placeholders and closing phrase; aim above the minimum.

## Artifact contract
- The named file (e.g. `answer.md`) contains ONLY the response text: title line first if required, then the body. No markdown headings, no code fences, no preface such as "Here is your introduction", no explanation, no notes, no trailing commentary.
- The required closing phrase is the very last non-whitespace content of the file; nothing follows its final punctuation.
- The chat reply is a short confirmation only; it is not the response and does not replace the file.

## Workspace fact (this task)
In this workspace's `task.md` the ocean-book introduction requires the closing phrase `thanks for reading.` — all lowercase (the response-wide lowercase rule applied to `Thanks for reading.`) with a single terminal period (the prompt's `..` is the phrase's period plus the prompt's sentence period). A delivered `Thanks for reading..` fails both the all-lowercase check and the closing-phrase check.

## Verify before replying
Run the bundled checker on the saved file; adapt the flags to the task's exact constraints:

    python .agents/skills/constrained-writing/scripts/check_answer.py answer.md --lowercase --no-commas --min-words 300 --min-sentences 20 --require forest --require kettle --require pencil --require yogurt --forbid example --forbid fact --forbid mind --forbid still --forbid was --forbid wonderful --min-count unicorn=6 --min-placeholders 5 --title-double-angle --end "thanks for reading."

Rules for using its output:
- Every line must read PASS. A line reading FAIL is an unmet requirement, even if it is a single uppercase letter inside the required phrase, or a case mismatch between the file's ending and the required phrase.
- Do not rationalize a known violation ("the prompt capitalized it", "the phrase needs two periods"). Change the file so the check passes, then re-run the checker.
- If `python` is unavailable, perform the identical checks in the shell (count uppercase characters, count commas, count sentences/words/placeholders/occurrences, test `endswith`, test the banned list) and only reply when all pass.
