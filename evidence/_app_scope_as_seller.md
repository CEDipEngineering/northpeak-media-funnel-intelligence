# App region scope: builder vs East seller (same API calls)

App `https://npm-command-center-7474650286343990.aws.databricksapps.com`. The app reads Lakebase as its own service principal, so it resolves each caller's regions by querying a row-filtered Unity Catalog table **as that caller** and enforces them on every route (`app/src/npm_command_center/backend/scope.py`). The region picker in the UI can only narrow the scope.

| API call | builder (media leadership) | East seller SP |
|---|---|---|
| `GET /api/me` | persona=leadership, regions=['Canada', 'Central', 'East', 'West'] | persona=seller, regions=['East'] |
| `GET /api/exec/kpis?fiscal_year=FY27` | committed=$2.05B, revenue at risk=$54.5M, JBPs=415 | committed=$0.70B, revenue at risk=$18.9M, JBPs=144 |
| `GET /api/exec/breakdown?by=sales_region&fiscal_year=FY27` | regions: East, Central, West, Canada | regions: East |
| `GET /api/queue?limit=500` | scope='all regions', open=1,364, at risk=$54.5M, regions in rows=['Canada', 'Central', 'East', 'West'] | scope='region East', open=491, at risk=$18.9M, regions in rows=['East'] |
| `GET /api/queue?region=West` | scope='region West', open=356, at risk=$13.9M, regions in rows=['West'] | HTTP 403: region West is outside your access |
| `GET /api/sellers` | 110 sellers, regions=['Canada', 'Central', 'East', 'West'] | 35 sellers, regions=['East'] |
| `GET /api/campaigns/<West campaign id>` | HTTP 200 | HTTP 404: campaign not in your open work queue |
| `GET /api/actions/recent` | 2 actions | 0 actions |
