---
name: constrained-writing
description: Use when TASK.md imposes several hard output constraints on one piece of writing - required title delimiters, include/exclude keywords, case or punctuation bans, minimum sentence or word counts, square-bracket placeholders or an exact closing phrase. Turns the constraints into a checklist and checks the saved file against every one.
---

# Constrained-writing deliverable check

TASK.md is the controlling source. Extract its constraints verbatim before drafting; never reuse a keyword list, threshold or phrase from this skill.

## Build the checklist

For every constraint record the exact required token(s), the exact excluded token(s), the threshold, and the scope (whole file unless stated). Tick an item only against the saved file, not the plan.

## Resolve constraints that touch the same words

- A global case rule (for example all lowercase) outranks the prompt's own capitalization of a required phrase. Apply the case rule to the required string itself and keep every other constraint.
- A global punctuation ban (for example no commas) covers the title, placeholders, keywords and closing phrase too.
- A required closing phrase is the final text. End the file with it once, do not duplicate its final punctuation to mirror the prompt's sentence period, and put no word after it.
- A required opening word is the exact first whitespace-delimited token, with no punctuation attached.
- Satisfy all constraints at once when a literal reading conflicts; record the choice in your reasoning, never in the artifact.

## Consistency traps in the saved text

- Included keywords: confirm each appears as a literal lowercase occurrence.
- Excluded keywords: scan the raw saved text case-insensitively for each keyword as a substring. An excluded short word can sit inside a longer allowed word, so a word-boundary or whole-word search is not enough; reword instead of changing case, joining words or hyphenating.
- Occurrence minimums (for example a word at least N times): count the exact required word form; plurals and inflections may not count.
- Placeholders: each placeholder is a distinct bracket token such as `[label]`, lowercase, with no comma or capital inside; supply at least the required number.
- Title: exactly one title wrapped in the required delimiters, containing no excluded substring and no banned punctuation.
- Sentence and word minimums: count sentence-ending punctuation and whitespace-delimited tokens on the saved file. A required closing phrase is one sentence.
- Deliverable purity: a file described as the evaluated response contains only the response, with no preamble, heading or confirmation; the short confirmation belongs in the chat reply.

## Before finishing

Read the saved file back and run a mechanical check for every checklist line: case, banned punctuation, excluded substrings, included keywords, occurrence counts, placeholder count, title delimiters, word count, sentence count and final phrase. If any check fails, edit the file, re-run the checks, and only then reply.
