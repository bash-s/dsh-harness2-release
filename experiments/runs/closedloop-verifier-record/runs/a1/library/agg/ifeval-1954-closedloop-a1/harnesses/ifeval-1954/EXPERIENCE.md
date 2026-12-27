# ifeval-1954

- adopted: `agg1`  (run `task-dsh-agg1/ifeval-1954/agg1`)
- components: 1 skills; 556 always-on chars

## Why this was chosen
trivial pool: single final at k=1; delivered without a selector session

## What each edit did
component: AGENTS.md
candidates: dom1, inv1, agg1
change: Base had only the generic sentence ("Work carefully in the workspace. Read TASK.md first..."). All three candidates appended always-on format rules. dom1 added one trigger line naming `.agents/skills/formatted-response/SKILL.md` plus "a required 'word' is matched as the standalone whitespace-delimited token (`Summary:` is not the word `Summary`)". inv1 added a three-bullet "Deliverable rules" block: format constraints are literal checks on the delivered file; a required starting word must be the paragraph's first whitespace-delimited token, with a task-anchored example ("In this workspace's poppy-seed task the last paragraph must begin `Summary `"); and re-open the written file and verify mechanically with `.agents/skills/format-constraints/scripts/check_format.py`. agg1 merged dom1's trigger line with inv1's mechanical-verify requirement and the token rule, and dropped inv1's task-specific poppy-seed sentence.
observed: base1 had no such instruction: in rollouts/base1.md:20 it reasoned "'Summary:' starts with 'Summary' as substring, and as word too ... Should be fine", chose `Summary:`, and its delivered last paragraph begins "Summary: Poppy seeds are..." (deliverables/base1/workspace__answer.md.txt:13); the verifier rejected it on length_constraints:nth_paragraph_first_word. Every edited rollout states the token reading at the start (rollouts/dom1.md:102, rollouts/inv1.md:41, rollouts/agg1.md:126) and its delivered last paragraph begins with the bare token `Summary` ("Summary of the main uses: ..." in dom1/agg1, "Summary Poppy seeds ..." in inv1; workspace__answer.md.txt:13 in each); all were ACCEPTED. No run varies this rule independently of the skill/checker changed in the same candidate, and each candidate has one recorded trajectory.
verdict: confounded

component: .agents/skills/formatted-response/SKILL.md
candidates: dom1, agg1
change: New on-demand skill. dom1's version has an "Analytic move" section, the full artifact contract (N paragraphs = N non-empty blocks, exactly one blank line between blocks with no leading/trailing blank line, a required word is the whole first/last whitespace-delimited token so `Summary:` fails, exact wording/case rules), consistency relations, and a manual self-check; it has no script and no step-by-step procedure, and it cites the domain rejection ("a response whose final paragraph began `Summary: Poppy seeds are...` was rejected"). agg1's adopted version merges that contract with inv1's 4-step procedure and checker invocation/semantics, rewrites the rejection citation as a direct statement of the token rule, and adds that a single trailing newline is an ordinary file ending that the checker accepts.
observed: Both rollouts loaded the skill at their first step (rollouts/dom1.md:14-15, rollouts/agg1.md:14-15) and then wrote a valid last-paragraph opener. dom1 had no script and still verified the first token manually (rollouts/dom1.md:116-121, "LastToken: [Summary]"), then spent two extra actions trimming a trailing newline (rollouts/dom1.md:123-130); agg1 ran the bundled checker once (rollouts/agg1.md:138-141, three PASS lines). Both ACCEPTED; base1 had no skill and was REJECTED. The skill change was bundled with the AGENTS.md rule (and in agg1 with the script), so its isolated contribution is not measured.
verdict: confounded

component: .agents/skills/format-constraints/SKILL.md
candidates: inv1
change: Alternative on-demand skill under a different name/path (`format-constraints`), focused on procedure: re-read TASK.md and write each explicit constraint as a literal predicate, write the deliverable to the named path, re-open it and run `.agents/skills/format-constraints/scripts/check_format.py` with flags built from the task, fix until exit 0; lists checker semantics including that attached punctuation (`Summary:`, `Summary,`) fails. It keeps no artifact-contract or consistency section.
observed: rollouts/inv1.md:14-15 loaded this skill and rollouts/inv1.md:48-51 ran the checker, which printed PASS for separator two-newlines, paragraphs (7 of 7) and first-word 7=Summary; the artifact was ACCEPTED. Acceptance matches dom1's skill-only run and agg1's merged skill, so this variant shows no acceptance difference from the others in the record; single rollout.
verdict: confounded

component: .agents/skills/formatted-response/scripts/check_format.py (agg1) / .agents/skills/format-constraints/scripts/check_format.py (inv1)
candidates: inv1, agg1
change: New 117-line deterministic checker, byte-identical in both candidates (only the parent skill directory differs). Normalizes CRLF line endings, strips a single trailing newline, splits on "\n\n", checks exact paragraph count, exactly two newlines between paragraphs (no leading/trailing blank line, no triple newline, no empty paragraph), and exact case-sensitive equality between paragraph K's first whitespace-delimited token and the required word; prints PASS/FAIL per check and exits 0/1/2.
observed: rollouts/inv1.md:48-51 and rollouts/agg1.md:138-141 ran it once after writing and got PASS with exit 0 on the delivered file; both ACCEPTED. dom1 did not ship it and was also ACCEPTED, using a hand-rolled check that still computed the first token (rollouts/dom1.md:116-121). base1's hand-rolled check only printed the first 30 characters of each paragraph (rollouts/base1.md:44,52) and never compared the token; it was REJECTED. Thus the checker produced an explicit token-equality check in the two accepted runs that ran it, but presence vs absence did not change acceptance (dom1 accepted without it), and it always co-occurred with an instruction to run it.
verdict: confounded

component: .agents/skills/README.md, scripts/README.md
candidates: dom1, inv1, agg1 (identical)
change: Not a candidate edit: both placeholder READMEs (c6/c7 template comments) are identical in dom1, inv1 and agg1 and in context/harness; the per-candidate diffs show them unchanged.
observed: Never read or referenced in any rollout; no execution difference.
verdict: no observed effect

## Transferable lesson
- **cue**: A task delivers a text file whose form is constrained literally — an exact number of paragraphs/blocks, exact separators, or a paragraph that must begin or end with a named word — so the harness must make the solver read and check the written text the way the constraint is judged.
- **lesson**: In the always-on AGENTS.md format rule and the on-demand formatting skill it triggers, require the finished file to be re-read and any required "word" to be compared as the paragraph's first (or last) whitespace-delimited token by exact equality — print the actual token and fail on mismatch — and state that attached punctuation (`Summary:`, `Summary,`) forms a different token; never accept a self-check that only prints the paragraph's leading characters or reasons that a prefix/substring satisfies "starts with".
- **evidence**: Rests on the AGENTS.md row, both SKILL.md rows and the check_format.py row. Concrete contrast: base1 (base_harness, no format rule) reasoned at rollouts/base1.md:20 that "'Summary:' starts with 'Summary' as substring, and as word too ... Should be fine", its self-check printed only "P7 starts: Summary: Poppy seeds are versa" (rollouts/base1.md:44,52), and the delivered last paragraph began "Summary:" (deliverables/base1/workspace__answer.md.txt:13) -> REJECTED on length_constraints:nth_paragraph_first_word. Every edited rollout carries the standalone-token rule and performed a token-exact first-token check (rollouts/dom1.md:116-121 "LastToken: [Summary]"; rollouts/inv1.md:48-51 and rollouts/agg1.md:138-141 checker PASS on first-word 7=Summary), and its delivered last paragraph begins with the bare token `Summary` -> ACCEPTED. The checker script itself is not required by this evidence (dom1 accepted without it); the shared change across all accepted runs and absent from base is the token-exact interpretation and check.
- **confidence**: medium — the base rejection, the divergent reading of "starts with the word" at base1.md:20/57, and the accepted runs' token-exact checks are explicit and consistent across all four trajectories, but each candidate changed AGENTS.md, a skill and (twice) a checker together, each has one recorded trajectory, and every per-component row is confounded, so the exact packaging (always-on rule vs skill vs script) is not isolated.
