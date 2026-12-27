---
name: format-check
description: Verify a saved deliverable against the exact text-format constraints TASK.md states (exact paragraph count, exact separators such as \n\n, required opening words) with the bundled deterministic checker. Use before confirming any task whose deliverable file has a fixed text shape.
---

# Format check

Trigger: TASK.md fixes the shape of a deliverable file — for example "exactly six paragraphs",
"separated by double line breaks (\n\n)" or "second paragraph must start with the word ...".

The file content is what is evaluated; your chat reply is not. A successful write call is not
evidence that the saved file matches.

1. Write the deliverable, then map each structural constraint in TASK.md to checker flags.
2. From the workspace root run (adjust the file and flags):

   python .agents/skills/format-check/scripts/check_deliverable.py answer.md --paragraphs 6 --starts-with 2:President

   Flags: `--paragraphs N`; `--sep` (default `\n\n`, escaped forms like `"\n\n"` accepted);
   repeatable `--starts-with INDEX:TEXT` (1-based; TEXT must begin the paragraph as a whole word).
3. Exit 0 means every check passed. On exit 1, read each FAIL line, edit the file, and re-run
   until exit 0. Do not relax or edit the checker to make a file pass. Exit 2 is a usage or
   unreadable-file error — fix the invocation, not the deliverable.
4. After the format check passes, confirm content requirements the checker cannot judge
   (topic, tone, facts) still hold in the final file; an edit made to fix format can damage them.
5. Only then reply with the short confirmation TASK.md asks for.

Workspace facts (verified on the base1 rollout):
- The evaluated artifact is its saved text, and a standalone headline line separated by a blank
  line counts as its own paragraph. In base1 the first draft opened with
  `**BREAKING (DEFINITELY REAL): ...**` as a title followed by a blank line, and the
  six-paragraph article split into 7; removing the unrequested title line fixed it. Do not add
  titles, headings, labels or fences TASK.md did not ask for, and do not wrap a required opening
  word in `**...**` — the checker and a literal prefix test both see those characters.
- Files written with the write/edit tools use LF line endings, so `\n\n` separators are literal
  `0x0A 0x0A`; a CRLF file would not split on `\n\n` and the checker fails it.
- TASK.md is at the workspace root; relative deliverable paths it names (e.g. `answer.md`) are
  relative to that same root. The chat reply is separate from the deliverable: write the full
  response to the file, then reply only with the confirmation TASK.md asks for.
