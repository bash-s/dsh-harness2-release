---
name: formatted-response
description: Use when a TASK fixes the form of a written deliverable -- exact paragraph, word, or sentence counts; a required opening or closing word; exact separators; or prescribed wording, case, or quotes. Covers how each form constraint is read against the delivered file, plus a bundled deterministic checker to run before finishing.
---

# Formatted response deliverables

## When this applies

A task asks for a written response (answer, explanation, essay, summary) delivered as a
file and imposes form rules on that text: "exactly N paragraphs", "the last paragraph
must start with the word X", "each paragraph should be separated by two new lines",
"include the phrase Y", "at most N words", "answer in the form of ...", "do not use ...".

## Procedure

1. Re-read TASK.md and write every explicit constraint as a literal predicate about the
   file that will be evaluated. Quote required words exactly, in the case the task gives.
2. Separate the content question ("what to say") from the form constraints ("what shape
   the text must have"). Both must hold in the same text; the constraint wins over
   stylistic preference.
3. Write the deliverable to the exact path the task names (e.g. `answer.md` in the
   workspace root).
4. Re-open the actual written file and verify each predicate with the bundled checker
   (build the flags from step 1; omit a check only when the task has no such constraint):

       python .agents/skills/formatted-response/scripts/check_format.py answer.md --paragraphs 7 --separator two-newlines --first-word 7=Summary

5. If any check prints FAIL, fix the deliverable and rerun. Do not finish until the
   script exits 0. Never weaken the checker or drop a constraint to make it pass -- fix
   the text. A successful write call does not prove the file's content; a check that
   only prints the first characters of a paragraph is not a check of the first token.

Checker flags:
- `--paragraphs N` requires exactly N non-empty paragraphs (split on blank lines), with no
  leading or trailing blank line.
- `--separator two-newlines` requires exactly two newlines between paragraphs (no triple
  newline, no empty paragraph).
- `--first-word K=WORD` requires paragraph K's first whitespace-delimited token to equal
  WORD exactly, case-sensitive. Attached punctuation (`Summary:`, `Summary,`) fails.
  Multiple `--first-word` flags are allowed.
- A single trailing newline at end of file is an ordinary file ending, not a trailing
  blank line; the checker accepts it.

## Artifact contract -- how a form rule is checked

- The evaluated object is the whole text of the response file from its first character
  to its last. A chat confirmation or summary of what was written is not the response.
- **Paragraphs** are blocks of text separated by the stated separator. "Exactly N
  paragraphs" means N non-empty blocks: no title, heading, bullet or numbered list
  lines, labels, preamble, or closing note, and no blank line inside a paragraph.
- **"Separated by two new lines"** means exactly one empty line between adjacent blocks,
  with no leading blank line and no trailing blank line after the final paragraph. A
  trailing blank line counts as an extra empty paragraph under a `\n\n` split.
- **A required opening or closing "word"** is a whole token: the first (or last)
  whitespace-delimited token of the marked paragraph must equal that word, in the case
  the task gives. Punctuation glued to the word changes the token and fails the check.
  For a final paragraph required to start with the word `Summary`, `Summary of uses:
  Poppy seeds...` and `Summary -- Poppy seeds...` begin with the token `Summary`, while
  `Summary:`, `Summary,`, `"Summary"`, and `(Summary)` do not -- `Summary:` starts with
  a different token and does not satisfy the constraint.
- A required closing word gets no sentence period, comma, or closing quote glued to it.
- **Exact wording/case** constraints: reproduce the given string character-for-character,
  including its punctuation and capitalization, even if the surrounding prose must bend.
- **Counts** apply to the final file text as delivered, not to a plan, draft, or partial
  edit. Word, sentence, and paragraph counts are read from the text as written; do not
  rely on the writing tool to normalize spacing or remove trailing blanks.
- If a format constraint conflicts with stylistic preference (e.g. the required first
  word reads oddly as a sentence opener), the constraint wins: choose a natural wording
  that still begins with the bare word (e.g. `Summary of the main uses: ...`).

## Consistency relationships

- Constraints compound inside the same text. Never satisfy one by adding a block: a
  standalone `Summary` heading line either changes the paragraph count or leaves the
  marked paragraph without the required opening word. Fold the required word into the
  first sentence of the paragraph that must carry it.
- The marked paragraph must carry real content (usually the summary of the body); do not
  give the required word its own paragraph.
- Every paragraph must contain substantive material answering the question; do not
  mention the counts, the format rules, or the writing process in the delivered text.
- Cover the question's scope across the paragraphs the task allots; when the task
  prescribes a final summary paragraph, the earlier paragraphs hold the detailed uses
  and the final one restates them. Keep facts consistent with each other across
  paragraphs.

## Before finishing (self-check on the delivered file)

Run the checker above, then re-read the delivered file as plain text against the task's
literal words:

- count the actual paragraph blocks (split on the required separator) and compare with
  the required number;
- read the first token of the marked paragraph and compare character-for-character with
  the required word;
- check that the separator between every adjacent pair is the required one, with no
  extra blank line and no trailing blank line;
- check any word/sentence count, required phrase, or case constraint on the final text;
- confirm the text answers the question and nothing in it discusses the format.

## Expert omissions

- Do not add titles, headings, captions, or notes explaining how the constraints are met.
- Do not leave the answer only in the chat reply while the delivered file falls short.
- The common failure is punctuation attached to a required word (`Summary:`); write the
  bare word followed by a space.
