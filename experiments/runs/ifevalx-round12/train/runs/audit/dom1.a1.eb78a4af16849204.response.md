<notes>
KEEP_BASE

No edits were made to context/harness/.

Evidence: the single rollout, base1, was ACCEPTED (10 of 10 checks), and its trajectory shows no practitioner-knowledge gap that a new DOM component would close.

- Before drafting, base1 correctly resolved every constraint interpretation (base1 lines 17-41): exactly 7 blocks split on the literal \n\n; paragraph 7 opening with the bare token `breeze` after the separator; the whole response wrapped in double quotation marks, with the closing quote placed after the required closing phrase and its single terminal period; `going` avoided entirely; lowercase `v` present in abundance; zero commas; six markdown *...* highlights; 14 all-caps tokens; and 29 sentences. Each carried a wide margin over the stated minimum.
- Its verification pass on the saved file (base1 lines 110-132) confirmed ParaCount 7, CommaCount 0, GoingCount 0, VcountLower 30, Sentences 29, Highlights 6, CapsCount 14, all four keywords present, and an ending matching the exact closing phrase followed by the closing quote. The artifact contract was met: `answer.md` contains only the response text and the chat reply is the short confirmation.
- The only anomaly was a false negative from shell string escaping: `StartsQuote` and `EndsQuote` printed False at line 112 even though the file was correct. The run itself rechecked with the quote character and confirmed True at lines 126-132. That is a command/script procedure concern owned by another candidate, not deliverable or practitioner knowledge, and it never reached the artifact.

No divergence, no repeated failure, and no realised or unrealised DOM risk appears in the trajectory. Adding a skill or always-on text would duplicate what the base harness already enforces and what this run already got right; KEEP_BASE keeps the accepted behavior unchanged.
</notes>
