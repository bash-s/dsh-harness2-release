---
name: field-value-delivery
description: Extract a single named field value from a workspace source file and deliver it as an output file plus a matching reply. Use for requests like "Read data.txt, create result.txt containing only the value from the status field, reply with that value."
---

# Single-field value delivery

## Controlling source
- The value comes only from the named field in the named workspace source file (in this workspace: `data.txt` at the workspace root, field `status`). Re-read the file in the current run; never supply the value from memory or from this example.
- In this workspace `data.txt` is a single `key: value` line (`status: READY` in the supplied instance). The field value is the text after the colon, trimmed of leading/trailing whitespace and line endings, with original case and spelling preserved: here it is `READY`, not `status: READY` and not `ready`.

## Artifact contract
- Write the requested artifact at the requested path (`result.txt`) containing ONLY the extracted value: one line, no field name, colon, label, quotes, markdown, explanation, or extra lines.
- The final reply must be exactly the same value, with no surrounding prose, quotes, or punctuation.
- The artifact content, the final reply, and the source field value must match byte-for-byte. Downstream use is literal: a reader or importer treats the whole file as the value, so any wrapper text breaks it.
- Do not modify the source file.

## Checks before finishing
- Confirm the controlling source was read and the named field located; value trimmed and case preserved.
- Confirm the artifact exists at the requested path and read it back: it contains only the value.
- Confirm the final reply is exactly that value.

## Conflicting or missing evidence
- If the named field is absent, empty, or appears multiple times with conflicting values, state the concrete ambiguity to the user instead of picking or inventing a value. Never invent a value or an authority to resolve it.
