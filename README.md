# claude-find-pota-hunts

Find and import past POTA hunter QSOs into the [claude-frontend-first-pota-logger](https://github.com/stevenmburns/claude-frontend-first-pota-logger) database.

## Goal

The POTA logger app records hunts going forward, but has no history of past hunts. This project scrapes/fetches past hunter QSOs from the POTA API and produces data that can be imported into the same SQLite schema.

## Approach

### 1. Try the POTA API first (preferred over scraping)

`api.pota.app` exposes public endpoints — no auth required for read access. Key endpoints:

```
# All QSOs where a callsign was the hunter
GET https://api.pota.app/hunter/{callsign}/qsos

# Stats / log for a specific activation
GET https://api.pota.app/activation/{reference}/qsos
```

If hunter QSO history is available via the API, HTML scraping is unnecessary.

### 2. Fall back to scraping pota.app if needed

If the API doesn't expose full hunter logs, scrape the `pota.app` activations page.
Candidate tools:
- **Python + requests + BeautifulSoup** — lightweight, good for static HTML
- **Playwright** — needed if the page is JS-rendered (likely, since pota.app is a React SPA)

### 3. Output format

Produce a JSON or CSV file of hunter QSOs in the same shape as the `qsos` table:

| column | source |
|---|---|
| `id` | generated UUID |
| `hunt_session_id` | derived from `session_date` + park reference |
| `park_reference` | from API/scrape |
| `callsign` | activator callsign |
| `frequency` | from API/scrape |
| `band` | derived from frequency |
| `mode` | from API/scrape |
| `timestamp` | from API/scrape |
| `synced` | 0 (local only until pushed) |

### 4. Import path

Options for getting the data into the browser SQLite database:
- **JSON file drag-and-drop import** in the logger app UI
- **Supabase upsert** — push to Supabase, let the logger app sync down on next load
- **Direct OPFS manipulation** — complex, probably not worth it

Supabase upsert is likely the cleanest path since the sync infrastructure already exists.

## Next steps

1. Explore `api.pota.app/hunter/{callsign}/qsos` — check what fields are returned and whether full history is included
2. Decide: API only, or scraping needed?
3. Write a Python script to fetch + transform to the target schema
4. Decide on import path (JSON file vs. Supabase)

## Related

- Logger app: [claude-frontend-first-pota-logger](https://github.com/stevenmburns/claude-frontend-first-pota-logger)
- POTA: [parksontheair.com](https://parksontheair.com)
- POTA API: `https://api.pota.app`
