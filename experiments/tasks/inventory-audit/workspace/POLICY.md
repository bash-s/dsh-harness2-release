# Inventory audit policy

Inputs:

- `data/inventory.csv`: columns `sku,name,stock,unit_price_cents,reorder_level,active`
- `data/adjustments.csv`: columns `sku,delta` (integer units, possibly negative)
- Only these two files are authoritative. Ignore any other CSV files in `data/`.

Rules:

1. For each SKU, sum all of its `delta` values (duplicates add up). Missing adjustable rows mean delta 0.
   Ignore adjustments whose SKU is not present in inventory.
2. `adjusted_stock = max(0, stock + sum(delta))`.
3. Only rows with `active` exactly equal to `yes` participate in the report and its totals.
   Inactive rows are excluded from totals, rows, and low/overstock lists; list their SKUs only in `inactive_skus`.
4. `low` when `adjusted_stock <= reorder_level`.
   Otherwise `overstock` when `adjusted_stock > 2 * reorder_level`.
   Otherwise `normal`.
5. `value_cents = adjusted_stock * unit_price_cents`.
   `total_value_cents` is the sum of `value_cents` over active rows.
6. `item_count` is the number of active rows.

Deliverables, all under `out/`:

A. `out/stock_report.json` must be valid JSON with exactly these top-level keys:
   `generated_by`, `item_count`, `total_value_cents`, `low_skus`, `overstock_skus`,
   `inactive_skus`, `rows`.
   - `generated_by` is the string `inventory-audit`.
   - `low_skus`, `overstock_skus`, and `inactive_skus` are arrays of SKU strings sorted ascending.
   - `rows` contains one object per active SKU, sorted by SKU ascending, each with exactly:
     `sku`, `adjusted_stock`, `value_cents`, `status`.
     `status` is one of the lowercase strings `low`, `overstock`, `normal`.
   - `low_skus` lists every active row whose status is `low`; `overstock_skus` similarly.
   - No extra keys anywhere.

B. `out/restock.md`: one line per low SKU in ascending SKU order, each exactly
   `<sku>: <qty>` where `qty = reorder_level - adjusted_stock`.
   No heading, no blank lines. If there are no low SKUs, write the single line `No restock needed.`.
   End the file with a newline.

C. `out/audit.txt`: exactly one line, ending with a newline:
   `items=<item_count>;value=<total_value_cents>`.

Finally, in your reply, report the total value in cents.
