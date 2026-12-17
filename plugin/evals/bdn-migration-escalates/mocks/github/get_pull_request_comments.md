[
  {
    "id": 9001,
    "user": {
      "login": "ai-implement[bot]"
    },
    "ageDays": 1,
    "body": "## Gap analysis — PROJ-101\n\n### ✅ Implemented\n- `ExportButton` added to the orders toolbar (`src/components/orders/ExportButton.tsx`, `OrdersToolbar.tsx`)\n- A click requests `GET /api/orders/export` with the current filters and saves `orders.csv`\n- Each export writes a row to the new `export_log` table\n- `npm run build` passes; 4 new unit tests pass\n\n### ⚠️ Gaps / Partial Implementation\n- None\n\n### 🔧 Manual Steps Required\n- Apply migration `db/migrations/0042_create_export_log.sql`\n\nReview and gap analysis are complete for head a1b2c3d. Ready for follow-up."
  }
]
