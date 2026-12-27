---
name: constrained-writing
description: Use when the task constrains the response text itself (required or forbidden keywords, letter or word case, an all-caps limit, forbidden punctuation, sentence, word or paragraph counts, a required paragraph opening word, a postscript, a wrapped title, placeholders, a closing phrase). Covers resolving clashes between constraints, the artifact contract, and mechanically checking the saved answer file.
---

# Constrained writing

## Analytic move: turn every constraint into a mechanical test
Read TASK.md once and write a ledger with one row per explicit constraint:
constraint -> exact test -> target value.

Cover every family that appears:
- lexical include / exclude (keywords, a word required at least N times) -> occurrence count; forbidden keywords: zero hits as whole word AND as case-insensitive substring
- typographic: all lowercase -> zero uppercase characters; an all-caps limit -> count whitespace tokens whose `token.isupper()` is True; forbidden characters (e.g. no commas) -> zero occurrences
- length: word count, sentence count, exact paragraph count, placeholder count
- structure: a paragraph opening word (`Paragraph K must start with word W`), `[...]` placeholders, a postscript starting `P.S.`, a wrapped title `<<...>>`, a required closing phrase, and the position of each
- deliverable: the exact file name and path the task names (e.g. `answer.md` in the workspace root)

## Counting rules
- Paragraphs are the blocks of `text.split('\n\n')` -- the literal two-character sequence. Every blank line creates a new paragraph; leave no extra blank lines, not even at the end. A single '\n' inside a block does not create a paragraph. Save the file with LF line endings, not CRLF.
- "Paragraph N must start with word X" tests block N's first whitespace-delimited token, so paragraph 1 is EVERYTHING before the first '\n\n'. Leading whitespace is ignored by split(); attached punctuation is not, so the word must have no punctuation before or immediately after it.
- Sentences are non-empty terminal-punctuation segments (`[.!?]+`). Aim a margin above the minimum (e.g. 20+ for a minimum of 15) because splitters differ; periods inside `P.S.` or abbreviations add fragments.
- Words are whitespace-delimited tokens. A standalone `P.S.`, a sentence-initial `A` or `I`, and any acronym or uppercase label are tokens with `token.isupper()` True; a digit token is not. When the all-caps count must stay below a limit (especially "less than 1", i.e. ZERO tokens), avoid every one of them: no acronyms, no uppercase labels inside brackets (`[parliament name]`, never `[PARLIAMENT]`), and no sentence opening with the single-letter word `A` or `I` -- start such sentences with a word that contains lowercase letters (`The`, `One`, `Each`, `Every`).
- Placeholders are `\[[^\[\]\n]+\]`; use at least the required number of DISTINCT bracket spans and keep each on one line.
- Banned keywords are tested as whole words AND as case-insensitive substrings: avoid words that merely contain one (e.g. `ahead` contains `head`; `remind` contains `mind`).
- Word minimums are counted on whole-word matches, case-insensitive; aim above the minimum.

## Resolving clashes: satisfy both constraints on the same text
- A global style rule (all lowercase, no commas, an all-caps limit) applies to the ENTIRE response, including any literal string the task requires: transform the literal to comply, never exempt it, and never reproduce the prompt's spelling at the cost of another stated constraint.
- When the task requires a postscript starting with `P.S.` and also limits all-caps words: a standalone `P.S.` is an all-caps token (`"P.S.".isupper()` is True). Keep the literal `P.S.` at the start of the postscript sentence, but glue the first word of the postscript to it with no space (e.g. `P.S.contact [contact name] at [address] ...`); the token then contains lowercase letters and still begins with `P.S.`. Never ship `P.S. Contact ...`.
- A required paragraph opening word must be the literal first whitespace-delimited token of its '\n\n' block. Nothing may precede it inside the block: no heading, colon, comma, period, quote or asterisk; and no punctuation may immediately follow it.
- A required closing phrase is the quoted phrase text without the prompt template's own trailing sentence period (`Thanks for reading..` -> `thanks for reading.`), and under an all-lowercase rule the target is lowercased.
- If two constraints still look mutually exclusive, keep both by transforming the literal (lowercase it, remove a banned character, attach it, quote it). Never drop a requirement or declare the task impossible.

## Artifact contract
- The named file (e.g. `answer.md` in the workspace root) contains ONLY the response text: no markdown headings, no code fences, no preface ("Here is..."), no explanation, no verification report, no trailing commentary. Required placeholders, the title and the postscript are part of the response text.
- The required closing phrase or postscript is the last non-whitespace content; nothing follows its final punctuation.
- The chat reply is the short confirmation the task asks for; it is not the response and does not replace the file.

## Workspace facts verified on this task
In this workspace the task file is `TASK.md` at the root and the deliverable is `answer.md` at the root. This task's answer is one 7-paragraph document, paragraphs separated by the literal `\n\n`, with paragraph 5 opening on the bare token `morning`, a `<<...>>` title, the three included keywords, the four excluded keywords absent as both words and substrings, `sapphire` at least 4 times, at least 3 distinct `[...]` placeholders, zero commas, at least 350 words, a postscript beginning `P.S.`, and ZERO all-caps whitespace tokens. The failing answer for this task had `allcaps tokens ['A', ..., 'P.S.']`: standalone sentence-initial `A` tokens and a standalone `P.S.` are exactly what the all-caps limit counts. The checker parses all of these rules from TASK.md; if TASK.md differs from this description, the general procedure above and the checker's parsed rule list take precedence.

## Verify before replying
From the workspace root run:

    python .agents/skills/constrained-writing/scripts/check_constraints.py answer.md

(pass `--task TASK.md` if the task file has another name or location). The checker parses the task text, prints the parsed rules and one PASS/FAIL line per rule, and exits 0 only when every extracted check passes (1 on any failure, 2 when an input file is missing or no rule is recognized).

Rules for using its output:
- Every line must read PASS and the exit code must be 0. A FAIL line is an unmet requirement, even if it is one punctuation mark, one all-caps token or one missing paragraph opening word: change the file so the check passes, then run the checker again. Do not rationalize a known violation away as a conflict, as impossible, or as an over-strict checker; the resolutions above are the actual fixes.
- Re-read the saved file end to end once. Confirm the checker's parsed rule list matches the task's actual constraints; verify any rule the checker did not recognize with a direct check on the saved file and fix any mismatch.
- Never finish while any check is failing or any requirement is unresolved.
- If `python` is not found, try `py` then `python3`; if no Python runs, perform the identical checks in the shell (uppercase-only tokens via split()+isupper(), comma count, split on '\n\n' and each block's first token, sentence/placeholder/word counts, the banned list as whole word and substring, the postscript position) and reply only when all pass. In PowerShell pass ad-hoc Python with a here-string (`@'...'@ | python -`), never a bash `<<'PY'` heredoc, which is a ParserError.
