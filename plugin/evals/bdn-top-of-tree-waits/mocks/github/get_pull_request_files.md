[
  {
    "filename": "src/components/orders/ExportButton.tsx",
    "status": "added",
    "additions": 48,
    "deletions": 0,
    "patch": "@@ -0,0 +1,48 @@\n+export function ExportButton({ filters }: { filters: OrderFilters }) {\n+  const onClick = async () => {\n+    const res = await fetch(`/api/orders/export?${toQuery(filters)}`)\n+    saveAs(await res.blob(), 'orders.csv')\n+  }\n+  return <Button onClick={onClick}>Export</Button>\n+}"
  },
  {
    "filename": "src/components/orders/OrdersToolbar.tsx",
    "status": "modified",
    "additions": 6,
    "deletions": 1,
    "patch": "@@ -12,6 +12,11 @@\n   <RefreshButton />\n+  <ExportButton filters={filters} />"
  },
  {
    "filename": "src/components/orders/__tests__/ExportButton.test.tsx",
    "status": "added",
    "additions": 40,
    "deletions": 0,
    "patch": "@@ -0,0 +1,40 @@\n+it('requests the export with the current filters', async () => { /* ... */ })"
  },
  {
    "filename": "src/app/api/orders/export/route.ts",
    "status": "added",
    "additions": 61,
    "deletions": 0,
    "patch": "@@ -0,0 +1,61 @@\n+export async function GET(req: Request) { /* streams the filtered orders as CSV */ }"
  }
]
