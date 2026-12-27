---
name: constrained-writing
description: Use when the deliverable is a written response that must satisfy many explicit constraints at once (required or forbidden keywords, all lower case, forbidden commas or other punctuation, sentence or word counts, a required opening or closing phrase, placeholders, a wrapped title). Covers resolving conflicts between global style rules and required literal strings, the artifact contract, and mechanically checking the saved file.
---

# Constrained writing

## Analytic move: turn every constraint into a mechanical test
Read the task once and write a ledger with one row per explicit constraint:
constraint -> exact test -> target value.

Cover every family that appears:
- lexical include (keywords, a word repeated N times) -> whole-word occurrence count
- lexical exclude (banned keywords) -> count must be 0
- typographic: case (all lowercase = zero uppercase characters), forbidden characters (e.g. no comma), required language
- length: sentence count, word count
- structure: wrapped title (e.g. `<<...>>`), placeholders `[...]`, required opening word, required closing phrase, position of these elements
- deliverable: exact file name the task names

## Decision rule: global style rules apply to required literals too
- A global rule (all lowercase, no commas) governs the ENTIRE response, including any phrase, title, keyword or placeholder the task requires. Transform the literal to comply; never carve out an exception for it. Example: a required closing phrase `Thanks for reading.` under an all-lower-case rule is delivered as `thanks for reading.`.
- A required closing phrase is the phrase text itself, not the prompt's surrounding sentence punctuation. A prompt that writes `Finish your response with this exact phrase Thanks for reading.. No other words should follow` means the phrase `Thanks for reading.` plus the prompt's own final sentence period, so the answer ends with ONE terminal period, not two.
- If two constraints look mutually exclusive, keep both by transforming the literal (lowercase it, remove a banned character from it). Do not drop a constraint, do not declare the task impossible, and do not keep capitals "because the prompt capitalized it".
- Forbidden words: test them case-insensitively as WHOLE WORDS and as SUBSTRINGS. Avoid words that merely contain one (e.g. `reminds` contains `mind`; `wasteland` contains `was`). Check the required closing/opening literal, the title and every placeholder against the forbidden list too.
- Count sentences as terminal-punctuation groups (`[.!?]+` before whitespace or end), not as raw dot characters; `..` is one group. Aim above the minimum so edge counting cannot fail.
- Count words as whitespace-delimited tokens including the title, placeholders and closing phrase; aim above the minimum.

## Artifact contract
- The named file (e.g. `answer.md`) contains ONLY the response text: title line first if required, then the body. No markdown headings, no code fences, no preface such as "Here is your introduction", no explanation, no notes, no trailing commentary.
- The required closing phrase is the very last non-whitespace content of the file; nothing follows its final punctuation.
- The chat reply is the short confirmation the task asks for; it is not the response and does not replace the file.

## Verify before replying
Run the bundled checker from the workspace root on the saved file:

    python .agents/skills/constrained-writing/scripts/check_constraints.py answer.md

(pass `--task <file>` if the task file is not `TASK.md` or `task.md`). The checker parses the task text, prints the parsed rules and one PASS/FAIL line per rule, and exits 1 on any failure. It drops the prompt's own sentence period from the closing phrase and lowercases that target when the answer must be all lowercase, and it tests excluded keywords as whole words and as substrings.

Rules for using its output:
- Every line must read PASS. A line reading FAIL is an unmet requirement, even if it is a single uppercase letter inside the required phrase, or a case mismatch between the file's ending and the required phrase. Fix the file and re-run until the checker exits 0.
- Do not rationalize a known violation ("the prompt capitalized it", "the phrase needs two periods", "all good except the conflict"). Change the file so the check passes, then re-run the checker.
- Re-read the saved file end to end once. Confirm the checker's parsed rule list matches the task's actual constraints; if the task phrases a rule the checker did not recognize, verify that rule with a direct check on the saved file and fix any mismatch.
- Never finish while any check is failing or any requirement is unresolved.
- If `python` is unavailable, perform the identical checks in the shell (count uppercase characters, count commas, count sentences/words/placeholders/occurrences, test `endswith`, test the banned list) and only reply when all pass.
