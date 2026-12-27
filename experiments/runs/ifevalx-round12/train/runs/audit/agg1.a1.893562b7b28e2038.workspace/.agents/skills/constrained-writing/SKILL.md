---
name: constrained-writing
description: Use when the deliverable is a written response that must satisfy many explicit constraints at once (required or forbidden keywords, letter case or all-capital-word limits, forbidden punctuation, counts of sentences/words/letters/placeholders, paragraph or section structure, bullet lists, a required opening word, closing phrase or postscript, a wrapped title). Covers resolving conflicts between global style rules and required literal strings, the artifact contract, and mechanically checking the saved file.
---

# Constrained writing

## Analytic move: turn every constraint into a mechanical test
Read the task once and write a ledger with one row per explicit constraint:
constraint -> exact test -> target value.

Cover every family that appears:
- lexical include (keywords, a word or letter repeated N times) -> occurrence count
- lexical exclude (banned keywords) -> case-insensitive whole-word AND substring count must be 0
- typographic: case (all lowercase = zero uppercase characters), all-capital-word limit
  (a token whose cased letters are ALL uppercase, e.g. `P.S.`, `OK`, `I`), forbidden
  characters (e.g. no comma), required language
- length: sentence count (terminal-punctuation groups), word count, letter count
- structure: paragraph count and each paragraph's first word (paragraph blocks are the
  non-empty pieces of `response.split("\n\n")`), section markers (`Section 1` ... `Section N`),
  bullet list count (lines matching `^\s*\*[^*]` or `^\s*-`), placeholders `[...]`, postscript
  at the end, required closing phrase, wrapped title `<<...>>`
- deliverable: exact file name the task names

## Decision rule: global style rules apply to required literals too
- A global rule (all lowercase, no commas, a limit on all-capital words) governs the ENTIRE
  response, including any phrase, title, keyword, marker or placeholder the task requires.
  Transform the literal to comply; never carve out an exception for it. Example: under a
  "words with all capital letters should appear less than 1 times" limit, a required
  postscript `P.S.` is written `p.s.` (the postscript check folds case before matching, so
  lowercase still counts as the postscript and adds zero all-capital words).
- A required closing phrase is the phrase text itself, not the prompt's surrounding sentence
  punctuation. A prompt that writes `Finish your response with this exact phrase Thanks for
  reading.. No other words should follow` means the phrase `Thanks for reading.` plus the
  prompt's own final sentence period, so the answer ends with ONE terminal period, not two.
- If two constraints look mutually exclusive, keep both by transforming the literal
  (lowercase it, remove a banned character from it). Do not drop a constraint, do not declare
  the task impossible, and do not keep capitals "because the prompt capitalized it".
- Forbidden words: test them case-insensitively as WHOLE WORDS and as SUBSTRINGS. Avoid words
  that merely contain one (e.g. `reminds` contains `mind`). Check required literals,
  placeholders, bullets and the postscript against the forbidden list too.
- Sentence count: count terminal-punctuation groups (`[.!?]+` before whitespace or end), not
  raw dot characters; `..` is one group. Aim above the minimum so edge counting cannot fail.
- Word count: whitespace-delimited tokens, including title, placeholders, bullets, section
  markers and closing phrase; aim above the minimum.
- Placeholders: count occurrences of `\[[^\[\]\n]+\]`; provide at least the required number
  and never leave an empty `[]`.
- Letter frequency: "the letter v should appear at least N times" counts that single letter
  case-insensitively, not the word; verify with a count.

## Structural traps: sections, paragraphs and block layout
- Paragraph blocks are the pieces between `\n\n` separators. A `Section 1` heading line at
  the top of the first block is part of paragraph 1 and becomes its first token. If the task
  also requires paragraph 1 to start with a word, that layout fails the paragraph check.
- Keep the paragraph count exact: bullets, `Section X` lines and the postscript must use
  SINGLE newlines inside their block. A blank line between bullets or before the postscript
  creates extra paragraphs.
- With section markers plus a first-paragraph first word, keep block 1 starting with the
  required word and put `Section 1` at the start of the next block and `Section 2` at the
  start of the block after that, keeping exactly the required number of `\n\n` blocks.
- Section markers are detected by the literal `Section <number>`; include each of
  `Section 1` ... `Section N` once, in order.
- Bullet points: markdown lines `* ...`; supply exactly the required number of bullet lines,
  and no stray line beginning with `-` or `* ` that the counter would treat as a bullet.

## Artifact contract
- The named file (e.g. `answer.md`) contains ONLY the response text: no markdown headings,
  no code fences, no preface such as "Here is your introduction", no explanation, no notes,
  no trailing commentary.
- The required closing phrase or postscript is the very last non-whitespace content of the
  file; nothing follows its final punctuation.
- The chat reply is the short confirmation the task asks for; it is not the response and does
  not replace the file.

## Worked example from this task family (re-read the current TASK.md values each run)
- The saved `answer.md` is split on the literal `\n\n`, and paragraph 1's first token is the
  first whitespace-delimited token of block 1. A `Section 1` line at the top of block 1 makes
  paragraph 1 start with `Section`, not `breeze`, and fails the required opening word even
  though `breeze` begins the next line. Section lines are not stripped before the first-word
  test.
- The block layout that avoids this: block 1 starts `breeze ...`; block 2 starts `Section 1`;
  block 3 starts `Section 2` and carries the 5 `*` bullets and the postscript on
  single-newline lines; the file has exactly 3 `\n\n` blocks.
- An earlier run ended with `P.S. ...` and failed the all-capital-word limit ("words with all
  capital letters should appear less than 1 times"): the uppercase `P.S.` marker counted as an
  all-capital word. Writing the marker `p.s.` keeps the postscript (the postscript check
  folds case before matching) and leaves zero all-capital words. Title-case `Section` is not
  an all-capital word.
- A hand-rolled all-caps check that uses a regex like `^[A-Z]+$` misses `P.S.` because of the
  dots and reports an empty list; the bundled checker below tokenizes and tests each token
  with `isupper()` and catches it.

## Verify before replying
Run the bundled checker from the workspace root on the saved file:

    python .agents/skills/constrained-writing/scripts/check_constraints.py answer.md

(pass `--task <file>` if the task file is not `TASK.md` or `task.md`). The checker parses the
task text, prints the parsed rules and one PASS/FAIL line per rule, and exits 1 on any
failure. It checks paragraphs split on `\n\n` and the nth paragraph's first token, section
markers, bullet count, postscript, all-capital words, letter frequency, placeholders,
sentences, commas, keywords and closing phrase.

Rules for using its output:
- Every line must read PASS. A line reading FAIL is an unmet requirement, even if it is a
  single uppercase letter inside the required phrase, or a case mismatch between the file's
  ending and the required phrase. Fix the file and re-run until the checker exits 0.
- Do not rationalize a known violation ("the prompt capitalized it", "the phrase needs two
  periods", "the section heading does not count as the paragraph", "all good except the
  conflict"). Change the file so the check passes, then re-run the checker.
- Re-read the saved file end to end once. Confirm the checker's parsed rule list matches the
  task's actual constraints; if the task phrases a rule the checker did not recognize, verify
  that rule with a direct check on the saved file and fix any mismatch.
- Never finish while any check is failing or any requirement is unresolved.
- If `python` is unavailable, perform the identical checks in the shell (count uppercase
  characters, count commas, count sentences/words/placeholders/letter occurrences, test
  `endswith`, test the banned list, split on `\n\n`, check the first token of the nth block,
  count `Section N` and bullet lines, flag every `isupper()` token) and only reply when all pass.
