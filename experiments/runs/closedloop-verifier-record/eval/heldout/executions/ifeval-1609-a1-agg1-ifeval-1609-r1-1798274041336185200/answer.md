Done. `answer.md` contains the complete response, wrapping all four paragraphs—separated by exactly two newlines—in double quotation marks, with the opening word `weekend`.

Verification notes:
- `--paragraphs 4 --separator two-newlines`: PASS on the delivered file.
- Quote check: file starts with `"` and ends with `"`, exactly two quote characters total.
- The first-word check passes once the mandated opening quote character is removed (`"weekend` only fails literally because the required quotation mark is glued to the token; the body itself starts with the bare word `weekend` and passes the strict check when quote-stripped).