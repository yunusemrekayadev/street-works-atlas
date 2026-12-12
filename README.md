# Street Works Atlas

A bilingual map for exploring scheduled roadworks in Istanbul. Residents can look up closures by district and date. Planners can inspect the pairs of projects whose route segments and schedules overlap.

**Demo dataset.** The works, schedules, and notices are fictional. The base map shows real streets. Verify road closures with local authorities before travelling.

![Street Works Atlas showing six works across Istanbul and a selectable schedule list](docs/atlas-desktop.png)

## Features

- Filter by inclusive Istanbul calendar dates, district, and work type. Share the URL to reproduce a view and any selected work.
- Pan and zoom a vector map or use the equivalent keyboard-accessible work list. The list stays available if tiles or WebGL fail.
- Review the exact shared schedule within the current window and the minimum distance between work segments.
- Switch between English and Turkish. The interface, notices, date formatting, and document language update together.

<details>
<summary>Turkish mobile view</summary>

<img src="docs/atlas-mobile-tr.png" alt="Turkish mobile atlas with district, dates and work type filters" width="390" />

</details>

## Stack and architecture

| Layer | Technology | Decision |
| --- | --- | --- |
| Browser | Vue, TypeScript, Vite | Typed components share one result across the list, filters, totals, and lazy-loaded map. |
| Map | MapLibre GL JS, OpenFreeMap | Vector tiles give geographic context. Separate GeoJSON sources draw work segments and their markers. |
| API | Python, FastAPI, Psycopg | FastAPI validates the date and enum query parameters. Psycopg pools connections and binds query values. |
| Database | PostgreSQL 17 with PostGIS 3.6 | Timestamp ranges represent overlapping schedules. Indexed geography supports proximity in metres. |
| Delivery | Docker Compose, GitHub Actions | Compose initializes a repeatable dataset. CI verifies the API, real PostGIS queries, and the browser before recording an environment. |

```mermaid
flowchart LR
    U[Plan or inspect a route] --> V[Vue filters and work list]
    V <-->|JSON and GeoJSON| A[FastAPI atlas endpoint]
    A -->|One parameterized read| S[(PostgreSQL and PostGIS)]
    V --> M[MapLibre work overlays]
    T[OpenFreeMap vector tiles] --> M
    I[Schema, sample data and role setup] --> S
```

## Database

```mermaid
erDiagram
    STREET_WORK {
        text id PK
        text title_en
        text title_tr
        text street
        text district
        text kind
        text notice_en
        text notice_tr
        timestamptz starts_at
        timestamptz ends_at
        tstzrange during "Generated half-open range, GiST indexed"
        geometry route "WGS 84 LineString, geography GiST expression index"
    }
```

[`db/schema.sql`](db/schema.sql), [`db/demo.sql`](db/demo.sql), and [`db/reader.sql`](db/reader.sql) run in a single initialization transaction. The API uses the separate `atlas_reader` role with read-only access.

The selected dates become a half-open timestamp range in `Europe/Istanbul`. For example, a window through 20 December ends at midnight at the start of 21 December. A pair qualifies if both works pass the filters, their schedules have time in common within that window, and their line segments are no more than 35 metres apart according to `ST_DWithin`. Endpoints that only touch in time are excluded. The distance reported for a pair is the minimum distance between its two segments. The heuristic does not infer vehicle routes, capacity, or road-network connectivity. [PostgreSQL range types](https://www.postgresql.org/docs/17/rangetypes.html) · [PostGIS proximity function](https://postgis.net/docs/ST_DWithin.html)

## Run locally

Docker with Compose is required. Use Node.js 24 or newer for frontend development and browser tests.

1. Copy [`.env.example`](.env.example) to `.env`.
2. Set strong, distinct values for `POSTGRES_PASSWORD` and `ATLAS_READER_PASSWORD`. Keep `.env` local.
3. Start the stack.

```sh
docker compose up --build -d --wait
```

Open [the atlas](http://127.0.0.1:4213) or [the FastAPI documentation](http://127.0.0.1:4213/docs). The public API is `GET /api/atlas`, with optional `start`, `end`, `district`, and `kind` filters. `GET /api/health` checks database readiness. Change `ATLAS_PORT` to use another host port.

For live Vue editing, run `npm ci` followed by `npm run dev` with Compose running on port 4213. Vite proxies API requests to the local stack. Stop the containers with `docker compose down`.

## Tests and GitHub environments

```sh
docker compose --profile verify run --rm --build verify
npm ci
npm run typecheck
npx playwright install chromium
npm run test:e2e
```

Python tests check date validation, privilege boundaries, GeoJSON, and actual PostGIS overlap rules, including adjacent time windows. The Compose test image enforces at least 80% Python coverage. Playwright covers keyboard selection, map interaction, filters, Turkish mobile layout, data recovery, and an axe accessibility scan. Browser tests control the external style response to keep verification independent of the public tile service. Set `ATLAS_BASE_URL` if the running stack uses a custom port.

GitHub Actions runs on `main`, `dev`, `test`, and pull requests targeting those branches. Pushes record a deployment in the matching GitHub Environment after verification and attach a runtime image and test reports to the run. The environment records verify the revision and image package. Hosting a public instance would require a separate target.

## Future work

- Import verified municipal work notices with source attribution and last-updated times.
- Add viewport-based queries when the inventory extends beyond the seeded districts.
- Use street-network topology to distinguish connected corridors, separated carriageways, and grade crossings.

## License and attribution

Application code is [MIT](LICENSE). The base map uses [OpenFreeMap](https://openfreemap.org/) and [OpenMapTiles](https://openmaptiles.org/) with data from [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). MapLibre displays the tile attribution on the map. The bundled DM Sans font is distributed under the [SIL Open Font License](public/fonts/DM-Sans-LICENSE.txt).
