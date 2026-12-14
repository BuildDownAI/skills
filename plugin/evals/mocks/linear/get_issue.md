{
  "id": "issue-101",
  "identifier": "PROJ-101",
  "title": "Add CSV export button to the orders list",
  "team": "PROJ",
  "url": "https://example.test/issue/PROJ-101",
  "state": {
    "name": "In Progress",
    "type": "started"
  },
  "labels": [
    "AI-Implement",
    "Ready for Review",
    "Feature",
    "frontend"
  ],
  "assignee": null,
  "parent": null,
  "children": [],
  "blockedBy": [],
  "blocks": [],
  "relatedTo": [],
  "project": {
    "name": "Orders export"
  },
  "description": "Add a button to the orders list that downloads the visible orders as a CSV file. Support asked for this so that account managers stop copying rows by hand.\n\n## Problem / Context\n\nThe orders list has filters and no export. The API already serves `GET /api/orders/export`.\n\n## Task\n\nAdd an `ExportButton` component to the orders toolbar. On click it requests `GET /api/orders/export` with the current filters and saves the response as `orders.csv`.\n\n## Files\n\n- Create: `src/components/orders/ExportButton.tsx`\n- Modify: `src/components/orders/OrdersToolbar.tsx`\n- Test: `src/components/orders/__tests__/ExportButton.test.tsx`\n\n## Acceptance Criteria\n\n- [ ] The orders toolbar shows an Export button\n- [ ] A click requests `GET /api/orders/export` with the current filters\n- [ ] `npm run build` passes\n\n## Dependencies\n\nBlocked by: none\n\n## Shape\n\nShape: deep-and-targeted\nMigration/backfill: no\nPattern anchor: `src/components/orders/RefreshButton.tsx`\nTrust boundary: none\nRollback: revert\nSetting surface: none\n"
}
