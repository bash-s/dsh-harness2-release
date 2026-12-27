---
name: constrained-writing
description: Use when the task constrains the response text itself (required or forbidden keywords, word or letter frequencies, all-caps words, sentence, word, bullet or placeholder counts, section markers, double-quotation wrapping, or a required closing phrase). Covers resolving clashes between explicit constraints, the artifact contract, and mechanically checking the saved answer file.
---

# Constrained writing

## Analytic move: turn every constraint into a mechanical test
Read TASK.md once and write a ledger with one row per explicit constraint:
constraint -> exact test -> target value.

Cover every family that appears:
- lexical include / exclude (keywords, a word or letter repeated N times) -> occurrence count; forbidden keywords: zero hits as whole word AND as case-insensitive substring
- typographic: all-caps words -> count whitespace tokens whose `token.isupper()` is True; lowercase -> zero uppercase characters; forbidden characters -> zero occurrences; markdown bullets starting `* `
- length: sentence count, word count, bullet count, placeholder count
- structure: a section marker; a required closing phrase; an outer double-quotation wrapper; `[...]` placeholders; and the position of each
- deliverable: the exact file name and path the task names (e.g. `answer.md` in the workspace root)

## Counting rules
- Sentences are non-empty terminal-punctuation segments (`[.!?]+`). Aim well above the minimum (e.g. 24+ for a minimum of 20) because splitters and periods inside placeholders or the closing phrase can change the count. Give every bullet a full sentence so bullet lines also count.
- Bullets are lines matching `^\s*\*\s+\S`; "exactly N" means exactly N such lines, one per line, using `* ` and not `-` or numbered lists. Do not use `*` for anything else (for example emphasis), or it will be counted as another bullet.
- Placeholders are `\[[^\[\]\n]+\]` spans. Use at least the required number of DISTINCT spans and keep each on one line; lowercase labels avoid accidentally adding all-caps words.
- Words are whitespace-delimited tokens. A "less than N" word limit is safest at zero occurrences; check that the word does not occur inside another word either.
- All-capital words are counted as whitespace tokens for which `token.isupper()` is True. A standalone `A`, `I`, acronym or uppercase bracket label also counts; the two `SECTION` tokens in the required section markers count too. For a minimum, use enough clear whole uppercase words (e.g. `DELICIOUS`, `CRISPY`, `HOMEMADE`, `FRESH`) to exceed the minimum even if single-letter tokens are counted differently.
- Letter frequency: count the letter case-sensitively in the saved file. Use at least the stated number of lowercase occurrences and verify with the checker.
- Required keywords: use each keyword exactly as spelled (lowercase, as a whole word) and keep it present in the final file. Do not rely on a word that merely contains a keyword.
- Required opening word: it must be the literal first whitespace-delimited token of its paragraph block, with nothing before it and no punctuation immediately after it.

## Resolving clashes: satisfy both constraints on the same text
- A required closing phrase is the phrase text itself, without the prompt template's own trailing sentence period. In this task the prompt prints `Thanks for reading..`: one period ends the phrase and the second is the prompt's sentence period, so the target phrase is `Thanks for reading.` with ONE terminal period. Never keep both periods.
- When the response must be wrapped in double quotation marks AND finish with that phrase, the phrase is the last text INSIDE the wrapper: the closing quotation mark follows the phrase's final period and is the last non-whitespace character of the file. The ending is `... Thanks for reading."`. Never keep the template's second period as in `... Thanks for reading.."`, and never place the closing quotation mark before the phrase so the file ends with a period instead of a quote. No words follow the phrase; the closing quotation mark is punctuation, not a word.
- The opening quotation mark precedes the first section marker in the normal layout: the file starts `"SECTION 1`. The wrapper belongs to the whole response, not to the section marker. A required outer quotation wrapper does not allow dropping either the wrapper or the closing phrase.
- If two constraints still look mutually exclusive, keep both by transforming the literal (apply the task's case or punctuation rule, attach it, quote it). Never drop a requirement or declare the task impossible.

## Artifact contract
- The named file (`answer.md` in the workspace root) contains ONLY the response text: no markdown headings beyond the required section markers, no code fences, no preface, no explanation, no verification report and no trailing commentary. Required section markers, bullets, placeholders and the closing phrase are part of the response text.
- The chat reply is only the short confirmation the task asks for; it is not the response and does not replace the file. Do not copy the long response into the chat reply.
- The entire response is wrapped in double quotation marks, and the closing phrase is the last non-whitespace text before the closing quotation mark.

## This workspace's verified facts
These facts come from the supplied `TASK.md` and the saved artifact; if TASK.md differs, its text and the checker's parsed rule list take precedence.
- The deliverable is `answer.md` in the workspace root.
- The prompt prints the closing literal `Thanks for reading..`; the target after removing the template's extra sentence period is `Thanks for reading.` (capital T, one final period). With the required outer double-quote wrapper, the file must end `Thanks for reading."`. A file ending `Thanks for reading.."` has kept the template's extra period and fails the closing-phrase check.
- The response must contain exactly 2 sections, marked `SECTION 1` and `SECTION 2` in uppercase, in order, each at the start of its section. With the wrapper, the file starts `"SECTION 1`.
- The response must contain exactly 7 markdown bullet lines, each written as `* ...`.
- The response must contain the exact lowercase keywords `engine`, `yarn` and `yogurt`, at least 5 distinct `[...]` placeholders, at least 20 sentences, at least 3 lowercase `z` letters, at least 3 all-capital words and fewer than 3 occurrences of `really` (zero is safest).
- The response is one double-quoted text; do not put a heading, preface or explanation before the opening quotation mark or any commentary after the closing quotation mark.

## Verify before replying
From the workspace root run:

    python .agents/skills/constrained-writing/scripts/check_constraints.py answer.md

(pass `--task TASK.md` if the task file has another name or location). The checker parses the task text, prints the parsed rules and one PASS/FAIL line per rule, and exits 0 only when every extracted check passes (1 on any failure, 2 when an input file is missing or no rule is recognized).

Rules for using its output:
- Every line must read PASS and the exit code must be 0. A FAIL line is an unmet requirement, even if it is one extra period, one missing bullet, one all-caps token or one missing closing quotation mark: change the file so the check passes, then run the checker again. Do not rationalize a known violation away as a conflict.
- Re-read the saved file end to end once. Confirm the checker's parsed rule list matches the task's actual constraints; verify any rule the checker did not recognize with a direct check on the saved file and fix any mismatch.
- In particular, confirm the saved file's last characters are `reading."` (one period, then the closing double quote) and that the whole file starts with the double quote before `SECTION 1`.
- Never finish while any check is failing or any requirement is unresolved.
- If `python` is unavailable, perform the identical checks in the shell: first/last non-whitespace character is `"`, the file's ending is `Thanks for reading."`, `split('\n\n')` and section/bullet counts, distinct `[...]` spans, sentence count, keyword hits, `really` count, `z` count, all-caps tokens via `split()` + `isupper()`, and `SECTION 1`/`SECTION 2` placement. On PowerShell never use a bash heredoc (`python - <<'PY'`); use a here-string or the checker script itself.
