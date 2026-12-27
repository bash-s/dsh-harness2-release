---
name: constraint-check
description: Use when the task lists explicit answer constraints such as an all-lowercase response, banned or required keywords, no commas, sentence or word counts, placeholders, bracket-wrapped title, or a required exact closing phrase. Covers conflict resolution and running the constraint checker before finishing.
---

# Constraint-check workflow

Use this when the task states explicit constraints on the answer's text (case,
punctuation, banned/required words, counts, placeholders, title format, required
opening or closing phrase).

1. Turn the task into a checklist before drafting. Note the deliverable path:
   when the task says the file content is the response that will be evaluated,
   the saved file carries the complete response and the chat reply is only the
   short confirmation the task asks for.
2. Resolve every tension by satisfying ALL constraints at once. Apply the
   task's global style rules (case, punctuation) to required strings too: a
   bracket title, a placeholder and a required closing phrase must themselves be
   lowercase in an all-lowercase answer.
3. Exact closing phrase: the instruction adds its own sentence period after the
   quoted phrase. In this workspace the task text
   `Finish your response with this exact phrase Thanks for reading.. No other words should follow`
   requires the answer to end with `thanks for reading.` -- lowercase and a
   single final period. Ending with `Thanks for reading..` fails both the
   all-lowercase check and the closing-phrase check. Nothing follows the phrase.
4. Draft with margin above every minimum (extra sentences and words), and avoid
   banned words with fresh wording rather than patching them out later.
5. Save the response to the exact file path the task names.
6. Run the bundled checker from the workspace root:

       python .agents/skills/constraint-check/scripts/check_constraints.py answer.md

   (pass `--task <file>` if the task file is not `TASK.md` or `task.md`). The
   checker prints the parsed rules and one PASS/FAIL line per rule and exits 1
   on any failure. Fix every FAIL and re-run until it exits 0.
7. Re-read the saved file end to end once. Confirm the checker's parsed rule
   list matches the task's actual constraints; if the task phrases a rule the
   checker did not recognize, verify that rule with a direct check on the saved
   file (for example checking the last characters against the lowercase
   single-period closing phrase).
8. Never finish while any check is failing or any requirement is unresolved.
   A self-written check that reports a failure (for example `uppercase=1`) must
   be fixed, not accepted as a conflict; a check you wrote yourself can also be
   wrong about the target, so compare against the task wording as resolved in
   step 2-3.
9. Reply with only the short confirmation the task requests.
