---
name: constrained-writing
description: Use when the deliverable is a written response that must satisfy many explicit constraints at once (required or forbidden keywords, all-lowercase or all-capitals words, forbidden commas or other punctuation, sentence or paragraph counts, a required paragraph opening word, section markers, bullet lists, placeholders, a required postscript or opening/closing phrase). Covers resolving apparent conflicts between global style rules and required literals, the artifact contract, and mechanically checking the saved file.
---

# Constrained writing

## Analytic move: turn every constraint into a mechanical test
Read the task once and write a ledger with one row per explicit constraint:
constraint -> exact test -> target value.

Cover every family that appears:
- lexical include/exclude (required words, banned keywords) -> whole-word AND substring occurrence counts (banned must be 0)
- typographic: case (all lowercase = zero uppercase characters; all-capitals-word limit = zero tokens whose letters are all uppercase), forbidden characters (e.g. no comma)
- length: sentence count, word count, letter-frequency count
- structure: sections (`Section 1`, `Section 2`, ...), paragraphs separated by exactly `\n\n`, required opening word of a numbered paragraph, bullet list (`* ` lines), placeholders `[...]`, postscript marker, wrapped title, required closing phrase
- deliverable: exact file name the task names (in this workspace usually `answer.md` in the workspace root; the file holds ONLY the response text and the chat reply is only the short confirmation)

## Decision rules: satisfy ALL constraints at once
- Global style rules apply to required literals too. A required phrase, title, keyword, placeholder or postscript marker must be transformed to comply (e.g. write the required postscript as `p.s.` when all-capitals words are limited), never exempted. Do not drop a constraint, do not declare the task impossible, and never keep a form "because the prompt spelled it that way".
- Required opening word vs a section heading: the required word must be the first whitespace-delimited token of that paragraph itself. Never put `Section 1` or any heading before it. In this workspace the section requirement is met by the `Section 1` and `Section 2` markers appearing in the response, so open paragraph 1 with the required word, then start paragraph 2 with `Section 1` and paragraph 3 with `Section 2`. That gives exactly three paragraphs and two marked sections without losing either constraint.
- In this workspace the all-capitals-word test applies str.isupper() to every whitespace-delimited token: `P.S.`, `A`, `I`, `OK`, `TV` and `[ADDRESS]` all count as all-capitals words, while `p.s.`, `Section`, `a` and `[address]` do not. So write the postscript marker as `p.s.` (postscript matching is case-insensitive) and avoid sentence-initial `A`, the pronoun `I`, acronyms and all-caps placeholders.
- Paragraphs are split on the literal `\n\n`: N paragraphs means exactly N non-empty blocks with N-1 blank-line separators and no extra blank lines anywhere. A markdown bullet list uses single newlines between its `* ` lines so it stays inside one paragraph. Exactly N bullet points means exactly N lines matching `^\s*\*\s+`.
- Count sentences as terminal-punctuation groups (`[.!?]+` before whitespace or end), not as raw dot characters; `..` is one group. Aim above the minimum (e.g. at least 20 when 17 are required) so boundary and abbreviation counting cannot fail. Bullet lines are sentences too.
- Count placeholders as square-bracket spans `[...]`; keep their contents lowercase words with no commas and no forbidden words.
- Forbidden words: test them case-insensitively as WHOLE WORDS and as SUBSTRINGS. Avoid words that merely contain one (e.g. `shoulder` contains `should`; `reminds` contains `mind`). Check every placeholder, section marker, postscript and required literal against the forbidden list too.
- Put the required postscript at the very end: the final non-empty line starts with its marker and nothing follows the postscript text.
- Count words as whitespace-delimited tokens including titles, placeholders and closing phrases; aim above the minimum.

## Artifact contract
- The named file (e.g. `answer.md`) contains ONLY the response text: title line first if required, then the body. No markdown headings, no code fences, no preface such as "Here is your introduction", no explanation, no notes, no trailing commentary.
- The required closing phrase or postscript is the very last non-whitespace content of the file; nothing follows its final punctuation.
- The chat reply is the short confirmation the task asks for; it is not the response and does not replace the file.

## Verify before replying
Run the bundled checker from the workspace root on the saved file:

    python .agents/skills/constrained-writing/scripts/check_constraints.py answer.md

(pass `--task <file>` if the task file is not `TASK.md` or `task.md`). The checker parses the task text, prints the parsed rules and one PASS/FAIL line per rule, and exits 1 on any failure. It covers commas, keywords, lowercase, all-capitals words, sentence/word counts, letter frequency, placeholders, sections, paragraphs and the nth-paragraph opening word, bullets, postscript markers and closing phrases.

Rules for using its output:
- Every line must read PASS. A FAIL line is an unmet requirement. Change the file so the check passes, then re-run the checker until it exits 0.
- Do not rationalize a known violation ("the prompt capitalized it", "the section marker has to come first", "all good except the conflict"). Change the file so the check passes, then re-run the checker.
- Re-read the saved file end to end once. Confirm the checker's parsed rule list matches the task's actual constraints; if the task phrases a rule the checker did not recognize, verify that rule with a direct check on the saved file and fix any mismatch.
- Never finish while any check is failing or any requirement is unresolved.
- If `python` is unavailable, perform the identical checks in the shell (count commas, uppercase characters, all-caps tokens, sentences, words, bullets, placeholders, section markers, paragraphs, occurrences, test `endswith` and the banned list) and only reply when all pass.
