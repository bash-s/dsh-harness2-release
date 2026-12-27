# ifeval-1122 baseline FAIL is NOT a model failure

The prompt asks for at least 4 hashtags (letter '#'). The official
`LetterFrequencyChecker.build_description` requires an alphabetic letter and silently
replaces '#' with a random ASCII letter. The baseline answer has 5 '#' and lowercase only;
its `follow_instruction_list` was `[True, False]`. The second False is an IFEval checker bug,
so this task is excluded from the benchmark count.

Valid IFEval baseline sample: 30 generated tasks, 29 pass, 1 invalid (this one).
The other 9 handpicked tasks and 20 random seeded tasks all passed.
