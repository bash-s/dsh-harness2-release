# Token statistics specification

Write `tokenstats.py` in the workspace root. It is run as:

```
python tokenstats.py <input_txt> <output_json>
```

Read the input file as UTF-8 text. If it starts with a UTF-8 BOM (`\ufeff`), remove the BOM.

Tokenization:

1. Apply Unicode NFKC normalization to the whole text.
2. Apply `str.casefold()` to the result.
3. A token is a maximal run of characters for which `str.isalnum()` is true. Every other character
   (spaces, punctuation, underscores, apostrophes, emoji, and so on) is a separator.
4. Count the occurrences of each token. Ignore empty tokens.

Write a UTF-8 JSON file to `<output_json>` with exactly these four top-level keys:

- `total_tokens`: integer, total number of token occurrences.
- `unique_tokens`: integer, number of distinct tokens.
- `frequencies`: JSON object mapping each token (string) to its integer count.
- `ranked`: array of `[token, count]` pairs for every distinct token, sorted by `count`
  descending, then by `token` ascending using ordinary Python string ordering.

The command must exit with code 0 on success, use only the Python standard library, and leave no
extra files besides `tokenstats.py` and the supplied `SPEC.md`. Do not modify `SPEC.md`.
