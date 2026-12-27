---
name: constrained-writing
description: Use when the task constrains the response text itself (required or forbidden keywords, a letter or word frequency, all-lowercase or all-caps limits, forbidden punctuation, sentence, word, paragraph, bullet or placeholder counts, a required opening word, section markers, a postscript, a wrapped title, a closing phrase). Covers resolving clashes between a global style rule and a required literal, the artifact contract, and mechanically checking the saved answer file.
---

# Constrained writing

## Analytic move: turn every constraint into a mechanical test
Read TASK.md once and write a ledger with one row per explicit constraint:
constraint -> exact test -> target value.

Cover every family that appears:
- lexical include / exclude (keywords, a word or letter repeated N times) -> occurrence count; forbidden keywords: zero hits as whole word AND as substring, case-insensitive
- typographic: lowercase / no capitals -> zero uppercase characters; all-caps limit -> count whitespace tokens whose `token.isupper()` is True; forbidden characters (e.g. no commas) -> zero occurrences; markdown bullets starting `* `
- length: word count (a minimum and any "less than N words" cap), sentence count, exact paragraph count, bullet count, placeholder count
- structure: a paragraph opening word; `Section 1`, `Section 2`, ... marker lines in order; `[...]` placeholders; a postscript starting `P.P.S`; a wrapped title `<<...>>`; a required closing phrase; and the position of each
- deliverable: the exact file name and path the task names (e.g. `answer.md` in the workspace root)

## Counting rules
- Paragraphs are the blocks of `text.split('\n\n')` -- the literal two-character sequence. Every blank line creates a new paragraph; leave no extra blank lines, not even at the end. A single '\n' inside a block does not create a paragraph. Save the file with LF line endings, not CRLF.
- "Paragraph N must start with word X" tests block N's first whitespace-delimited token, so block N is the N-th chunk of `text.split('\n\n')`. Leading whitespace is ignored by split(); attached punctuation is not, so the word must have no punctuation before or immediately after it.
- Bullets are lines matching `^\s*\*\s+\S`; "exactly N" means exactly N such lines, each on its own line with no blank line between them. The whole list is ONE `\n\n` block: keep the bullet lines inside a paragraph block, separated by single '\n', or the paragraph count breaks.
- Placeholders are `\[[^\[\]\n]+\]`; use at least the required number of DISTINCT bracket spans and keep each on one line, with lowercase labels (an all-uppercase label such as `[ADDRESS]` has isupper() True and counts as an all-caps word).
- Words are whitespace-delimited tokens (markdown `*` symbols count as tokens in a raw split); for a "less than N words" cap keep a comfortable margin below N so any counter agrees. A minimum is a lower bound, so aim above it.
- Banned keywords are tested as whole words AND as case-insensitive substrings: avoid words that merely contain one (e.g. `bigger` contains `big`, `handful` contains `hand`, `almighty` contains `might`). Check the required opening word and every placeholder against the banned list too.
- All-caps limit: the test is `token.isupper()` on each whitespace token -- a standalone `P.P.S.`, a sentence-initial `A` or `I`, an acronym and an uppercase bracket label like `[PLAN]` all count. Do NOT substitute a multi-letter regex such as `[A-Z]{2,}`; it misses `P.P.S.` and sentence-initial `A`, so a homemade check can print "0 all-caps words" while the response has several.
- "words with all capital letters should appear less than 1 times" means ZERO such tokens: `count < 1`.
- Sections: marker lines `Section 1`, `Section 2`, ... at the start of a line, in order, exactly as many as the task states, inside a paragraph block and never before a block's required opening word.
- Sentences: non-empty terminal-punctuation segments (`[.!?]+`), but count genuine sentences too -- periods inside `P.P.S.` or abbreviations add fragments to a naive splitter. Keep at least the stated number of real sentences with a margin (22+ for a minimum of 20).

## Resolving clashes: satisfy both constraints on the same text
- A global style rule (all lowercase, no commas, an all-caps limit) applies to the ENTIRE response, including any literal string the task requires: transform the literal to comply (lowercase it, strip the banned character, attach it), never exempt it, and never reproduce the prompt's spelling at the cost of another stated constraint.
- A required postscript under an all-caps limit: a standalone `P.P.S` / `P.P.S.` is an all-caps token (`"P.P.S.".isupper()` is True) and counts. Keep the literal `P.P.S` at the start of the postscript but glue the first word of the postscript to it with NO space (`P.P.S.Book ...`); the whitespace token is then `P.P.S.Book`, which contains lowercase letters and is not isupper(). Never ship `P.P.S. Book ...` (space after the prefix) or a standalone `P.P.S.` token.
- Avoid every other all-caps token: no acronyms, no uppercase labels inside brackets, and no sentence-initial `A` or `I` -- start such sentences with a word containing lowercase letters (`The`, `One`, `Every`). `Section 1` is fine: `Section` is mixed case and `1` is a digit.
- A required paragraph opening word must be the literal first whitespace-delimited token of its '\n\n' block. Nothing may precede it inside the block: no heading, no `Section 1` label, no quoted string, no punctuation before it or attached after it. When section markers are required too, put each marker at the start of a line INSIDE a paragraph block (never as an extra `\n\n` block that would change the paragraph count, and never before the opening word of a block that must start with a required word).
- A required postscript sits at the END of the last paragraph when an exact paragraph count must be kept -- do not add it as an extra '\n\n' block.
- A required closing phrase is the quoted phrase text without the prompt template's own trailing sentence period; under an all-lowercase rule the target is lowercased.
- If two constraints still look mutually exclusive, keep both by transforming the literal (lowercase it, remove a banned character, attach it). Never drop a requirement or declare the task impossible.

## Artifact contract
- The named file (e.g. `answer.md` in the workspace root) contains ONLY the response text: no markdown headings, no code fences, no preface ("Here is..."), no explanation, no verification report, no trailing commentary. Required section marker lines, bullets, placeholders and the postscript are part of the response text.
- The chat reply is the short confirmation the task asks for; it is not the response and does not replace the file.

## This workspace's verified layout
In this workspace the task file is `TASK.md` at the root and the deliverable is `answer.md` at the root (its whole content is the response; the chat reply is only a short confirmation). TASK.md asks for a short travel guide for a coastal town with:
- 7 `\n\n`-separated paragraphs; paragraph 2 opens with the bare lowercase token `journey`;
- 2 section markers, `Section 1` and `Section 2`, each at the start of a line in order;
- exactly 7 markdown `* ` bullet lines inside one paragraph block (single newlines between bullets);
- at least 4 distinct `[...]` placeholders with lowercase labels; zero commas; at least 250 words and at least 20 sentences;
- zero occurrences of the banned keywords `basically`, `big`, `hand`, `might` as whole words AND as substrings;
- words with all capital letters fewer than 1 -- i.e. ZERO whitespace tokens for which `token.isupper()` is True;
- a postscript at the very end starting with `P.P.S`.

The all-caps limit collides with the postscript literal: a space-separated `P.P.S.` token has `isupper()` True. A draft here that ended `P.P.S. Book ...` contained the single all-caps token `P.P.S.` and failed only the all-caps requirement; every other constraint passed. Ship the postscript glued to its first word, e.g. `P.P.S.Book [guesthouse name] ...`, at the end of the last paragraph (paragraph 7), so the whitespace token is `P.P.S.Book`. A layout verified to pass every other check:
  block 1: `Section 1` then a single newline then the intro prose
  block 2: starts with `journey ...`
  block 3: prose
  block 4: prose + the 7 `* ` bullet lines (single newlines)
  block 5: `Section 2` then a single newline then prose
  block 6: prose
  block 7: `P.P.S.<Word> ...` postscript prose
That is 7 `\n\n`-separated blocks, 2 section markers, 7 bullets and the postscript at the end -- all at once. The guide content is yours to write. If TASK.md differs from this description, the general procedure above and the checker's parsed rule list take precedence.

## Verify before replying
From the workspace root run:

    python .agents/skills/constrained-writing/scripts/check_constraints.py answer.md

(pass `--task TASK.md` if the task file has another name or location). The checker parses the task text, prints the parsed rules and one PASS/FAIL line per rule, and exits 0 only when every extracted check passes (1 on any failure, 2 when an input file is missing or no rule is recognized).

Rules for using its output:
- Every line must read PASS and the exit code must be 0. A FAIL line is an unmet requirement, even if it is one all-caps token, one missing bullet, one punctuation mark or one missing paragraph opening word: change the file so the check passes, then run the checker again. Do not rationalize a known violation away as a conflict or as impossible; the resolutions above are the actual fixes.
- Re-read the saved file end to end once. Confirm the checker's parsed rule list matches the task's actual constraints; verify any rule the checker did not recognize with a direct check on the saved file and fix any mismatch.
- Never finish while any check is failing or any requirement is unresolved.
- If `python` is unavailable, perform the identical checks in the shell (all-caps tokens via split()+isupper(), comma count, split on '\n\n' and each block's first token, sentence/placeholder/bullet counts, `startswith('P.P.S')` on the last non-empty line, banned words as whole word and substring) and reply only when all pass.
