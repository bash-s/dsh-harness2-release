---
name: constrained-writing
description: Use when the task constrains the response text itself (required or forbidden keywords, letter or word case/frequency, all-caps counts, punctuation, sentence, word, paragraph, bullet, placeholder or section counts, a required opening word, a closing phrase, or double-quotation wrapping). Covers resolving clashes between constraints, the artifact contract, and mechanically checking the saved answer file.
---

# Constrained writing

## Analytic move: turn every constraint into a mechanical test
Read TASK.md once and write a ledger with one row per explicit constraint:
constraint -> exact test -> target value.

Cover every family that appears:
- lexical include / exclude (keywords, a word or letter repeated N times) -> occurrence count; forbidden keywords: zero whole-word AND case-insensitive substring hits
- typographic: all-lowercase -> zero uppercase characters; all-caps minimum/maximum -> whitespace tokens whose `token.isupper()` is True; forbidden characters -> zero occurrences
- length: sentence count, word count, exact paragraph count, exact bullet count, distinct placeholder count, section count
- structure: entire response wrapped in double quotation marks; required closing phrase; `SECTION 1`, `SECTION 2` markers; placeholders `[...]`; a required opening word; and the position of each
- deliverable: the exact file name and path the task names (e.g. `answer.md` in the workspace root)

## Counting rules
- Sentences are non-empty terminal-punctuation segments (`re.split(r'[.!?]+', text)`); aim above the minimum (e.g. 22+ for a minimum of 20) because splitters differ and the closing phrase adds a segment.
- Words are whitespace-delimited tokens. All-caps counting uses `token.isupper()`, so standalone `A` or `I`, acronyms and tokens with punctuation attached (e.g. `"SECTION`) also count. `SECTION 1` and `SECTION 2` already contribute two all-caps tokens (`SECTION` twice); for a minimum of 3 add at least one more clear uppercase word such as `DELICIOUS`.
- Bullets are lines matching `^\s*\*\s+\S`; "exactly N bullet points" means exactly N such lines in the whole response. Keep them as markdown `* ` bullets and do not use `*` anywhere else at line start.
- Placeholders are bracket spans `\[[^\[\]\n]+\]`; use at least the required number of DISTINCT lowercase-labelled spans (e.g. 6 for a minimum of 5) so occurrence and distinct counts both pass.
- `the word X should appear less than N times` counts both whole-word and case-insensitive substring occurrences; zero occurrences is safest (for `really`, avoid words that merely contain it).
- Letter frequency: count the exact letter as written in the task (`z` means lowercase `z`); include at least N occurrences, with a margin. Good lowercase-z words include pizza, zucchini, zest, amazing, frozen.
- Keywords: include the keyword list verbatim as standalone lowercase words (for `['engine', 'yarn', 'yogurt']` use those exact spellings) so whole-word and substring checks agree.
- Sections: the task's markers are `SECTION 1` and `SECTION 2`; keep those exact uppercase marker strings in order, each at the start of a line. The opening quotation mark may sit directly before the first marker (`"SECTION 1`), and exactly two markers must appear.
- Required opening word: it must be the literal first whitespace-delimited token of its paragraph block, with nothing before it and no punctuation immediately after it.
- "Wrap your entire response with double quotation marks" means the saved file's first non-whitespace character is `"` and its last non-whitespace character is `"`. Use no inner double quotation marks so the wrapper is unambiguous.

## Resolving clashes: satisfy both constraints on the same text
- A required closing phrase is the phrase text itself, WITHOUT the task template's own appended sentence period: a prompt that prints `Thanks for reading..` means the phrase `Thanks for reading.` plus the template's sentence period, so the delivered phrase has ONE terminal period: `Thanks for reading.` Do not keep the printed `..` "because the prompt spelled it that way".
- When the response must be wrapped in double quotation marks AND finish with a closing phrase, the phrase is the last text INSIDE the wrapper: the closing quotation mark follows the phrase's final period and is the last character of the file. The complete ending is `...Thanks for reading."` (one period, then `"`). Nothing follows the closing quotation mark. Never move the phrase after the closing quotation mark, never drop the wrapper, and never ship `.."` or `.".`
- If two constraints still look mutually exclusive, keep both by transforming the literal (adjust its punctuation/case/wrapper placement). Never drop a requirement or declare the task impossible.
- Never rationalize a failing check away as a conflict or as impossible: the resolutions above are the actual fixes.

## Artifact contract
- The named file (`answer.md` in the workspace root) contains ONLY the response text: no markdown headings beyond the required section markers, no code fences, no preface, no explanation, no verification report and no trailing commentary. Required section markers, bullets, placeholders and the closing phrase are part of the response text.
- The chat reply is only the short confirmation the task asks for; it is not the response and does not replace the file. Do not copy the long response into the chat reply.
- The entire response is wrapped in double quotation marks, and the closing phrase is the last non-whitespace text before the closing quotation mark.

## This workspace's verified layout
In this workspace the task file is `TASK.md` at the workspace root and the deliverable is `answer.md` at the workspace root; its whole content is the response text, and the chat reply is only a short confirmation. The task asks for a description of a favorite meal and why it is liked with all of these at once:
- entire response wrapped in double quotation marks (file starts `"` and ends `"`);
- 2 sections marked `SECTION 1` and `SECTION 2` in order;
- exactly 7 markdown `* ` bullet lines;
- at least 5 distinct `[...]` placeholders;
- keywords `engine`, `yarn`, `yogurt` present;
- the word `really` fewer than 3 times (zero is safest);
- words with all capital letters at least 3 times (`SECTION` twice already contribute 2; add at least one more uppercase word);
- at least 20 sentences (aim 22+);
- the letter `z` at least 3 times (lowercase).

A layout that satisfies all checks at once:
  line 1: `"SECTION 1`
  body prose describing the meal and reasons, containing the keywords, `really` at most twice, 20+ sentences and three lowercase `z` occurrences;
  7 bullet lines each starting `* ` (anywhere among the sections);
  `SECTION 2` at the start of a line before the second section;
  final line/text: `Thanks for reading."` with nothing after the closing quotation mark.
If TASK.md differs from this description, the general procedure above and the checker's parsed rule list take precedence.

## Verify before replying
From the workspace root run the bundled checker on the saved answer file:

    python .agents/skills/constrained-writing/scripts/check_constraints.py answer.md

(pass `--task TASK.md` if the task file has another name or location). The checker parses the task text, prints the parsed rules and one PASS/FAIL line per rule, and exits 0 only when every extracted check passes (1 on any failure, 2 when an input file is missing or no rule is recognized).

Rules for using its output:
- Every line must read PASS and the exit code must be 0. A FAIL line is an unmet requirement, even if it is one punctuation mark, one all-caps token or one missing quote: change the saved file so the check passes, then run the checker again. Do not rationalize a known violation away as a conflict.
- Re-read the saved file end to end once. Confirm the checker's parsed rule list matches the task's actual constraints; verify any rule the checker did not recognize with a direct check on the saved file and fix any mismatch.
- Never finish while any check is failing or any requirement is unresolved.
- If `python` is unavailable, perform the identical checks in the shell (first/last character quote check, bullet-line count, `SECTION 1`/`SECTION 2` count, distinct bracket placeholders, keyword hits, `really` count, all-caps whitespace tokens via `split()` + `isupper()`, sentence segments, lowercase `z` count, and `endswith('Thanks for reading.')` on the unquoted inner response) and reply only when all pass.
- On PowerShell never use a bash heredoc (`python - <<'PY'`, which fails with ParserError); run the checker script directly, or use a here-string (`$code = @' ... '@; $code | python -`).
