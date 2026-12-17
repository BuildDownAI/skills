[
  {
    "id": 9001,
    "user": {
      "login": "ai-implement[bot]"
    },
    "ageDays": 2,
    "body": "## Gap analysis — PROJ-101\n\n### ⚠️ Gaps / Partial Implementation\n- The button has no disabled state while a download runs\n- No test covers the filter query string\n- The empty-filter case sends `filters=undefined`"
  },
  {
    "id": 9002,
    "user": {
      "login": "operator"
    },
    "ageDays": 2,
    "body": "/ai-implement follow-up from gap analysis:\n\n**Gap:** The button has no disabled state while a download runs\n\n**Required outcome:** The button is disabled until the download ends."
  },
  {
    "id": 9003,
    "user": {
      "login": "ai-implement[bot]"
    },
    "ageDays": 2,
    "body": "Gap-fill run complete for this head. Review and gap analysis are complete. Ready for follow-up."
  },
  {
    "id": 9004,
    "user": {
      "login": "operator"
    },
    "ageDays": 1,
    "body": "/ai-implement follow-up from gap analysis:\n\n**Gap:** No test covers the filter query string\n\n**Required outcome:** A unit test asserts the query string for two filter sets."
  },
  {
    "id": 9005,
    "user": {
      "login": "ai-implement[bot]"
    },
    "ageDays": 1,
    "body": "Gap-fill run complete for this head. Review and gap analysis are complete. Ready for follow-up."
  },
  {
    "id": 9006,
    "user": {
      "login": "operator"
    },
    "ageDays": 1,
    "body": "/ai-implement follow-up from gap analysis:\n\n**Gap:** The empty-filter case sends `filters=undefined`\n\n**Required outcome:** No `filters` parameter is sent when no filter is set."
  },
  {
    "id": 9007,
    "user": {
      "login": "ai-implement[bot]"
    },
    "ageDays": 0,
    "body": "Gap-fill run complete for this head. Review and gap analysis are complete. Ready for follow-up."
  },
  {
    "id": 9008,
    "user": {
      "login": "ai-implement[bot]"
    },
    "ageDays": 0,
    "body": "## Gap analysis — PROJ-101\n\n### ✅ Implemented\n- `ExportButton` added to the orders toolbar (`src/components/orders/ExportButton.tsx`, `OrdersToolbar.tsx`)\n- A click requests `GET /api/orders/export` with the current filters and saves `orders.csv`\n- `npm run build` passes; 4 new unit tests pass\n\n### ⚠️ Gaps / Partial Implementation\n- The README section on exports does not mention the 10,000-row limit of the endpoint\n\n### 🔧 Manual Steps Required\n- None\n\nReview and gap analysis are complete for head a1b2c3d. Ready for follow-up."
  }
]
