---
name: text-constraints
description: Use when TASK.md asks for a written response with an explicit list of text constraints such as required or forbidden keywords, lowercase or punctuation bans, sentence or word counts, a required closing phrase, a repeated word, or square-bracket placeholders.
---

# Text constraint response

Use this workflow when TASK.md contains explicit text constraints. The goal is to satisfy every constraint at once and to verify the saved file mechanically before replying.

## Deliverable

- Write the complete response itself to the file TASK.md names. In this task family that is `answer.md` in the workspace root.
- The file content is what is evaluated. Do not add a preamble, headings, explanations, or markdown fences unless the task asks for them. The chat reply is only the short confirmation the task requests.

## Before drafting

- List every constraint from TASK.md with its exact threshold or keyword list, and shape the answer to match it.
- Treat forbidden keywords as case-insensitive substrings: avoid any longer word that contains one. For `was`, this rules out `washed`, `waste` and `wasteland`; for `still`, `stillness` and `distill`; for `fact`, `factory`, `artifact` and `factual`; for `mind`, `remind` and `mindful`. Plurals and inflections (for example `examples` or `facts`) also count.
- Include required keywords as the exact literal word, lowercased when the response must be all lowercase.
- A title must be wrapped in double angular brackets, for example `<<poem of joy>>`.
- Placeholders are square-bracket tokens with lowercase contents, for example `[address]`; place at least the requested number.
- For an all-lowercase response, lowercase every letter including the title, placeholders, opening words, and closing phrase.
- For sentence count, end each sentence with a period and avoid abbreviations or decimals that split one sentence into two; leave a margin above the minimum. For word count, count whitespace-separated tokens in the saved file and leave a margin.
- For repeated-word requirements, use the exact word at least the requested number of times; do not rely on plurals or inflections.

## Constraint collisions

When two rules touch the same word, satisfy both at once by applying the task's case and punctuation rules to the required word or phrase itself; never reproduce prompt capitalization at the cost of a stated rule.

- In this task template the closing phrase is printed as `Thanks for reading..`: the second period is the prompt's sentence punctuation, so the phrase itself is `Thanks for reading.`. In an all-lowercase response, end with `thanks for reading.` (lowercase and one terminal period), and put nothing after it.
- A no-commas rule covers the whole file, including the title, placeholders, and closing phrase. Rewrite with `and` or periods, or restructure the sentence.
- Keep the required order and wording the task names, and satisfy the other rules on top of that shape.

## Mechanical check

- From the workspace root run:
  `python .agents/skills/text-constraints/scripts/check_constraints.py TASK.md answer.md`
- The script prints one PASS/FAIL/MANUAL line per recognized constraint and a SUMMARY, and exits 0 (all passed), 1 (a FAIL), or 2 (unreadable input or an UNPARSED constraint sentence). It checks required keywords and repeated words as whole-word occurrences and forbidden keywords as case-insensitive substrings.
- Fix every FAIL, then rerun. For an UNPARSED sentence, verify it by hand; do not assume it passed. MANUAL items (such as English wording) still need your own reading of the file.
- If the script fails to run, read the error and correct the invocation once; never repeat the identical failing command. If it still cannot run, fall back once to re-reading the checklist and the file by hand.
- After the check passes, re-read the delivered file with the read tool, confirm its name and location are exactly what TASK.md asked for, and only then send the short confirmation.
