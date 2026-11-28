# SIA API Workflow Kit

One command runs the whole training environment for the AI-native Postman
Agent Mode + Newman data-driven testing course, and any future course that
reuses the SIA Library training APIs. Everything is inside one Docker image:
three training APIs, the Postman collection + environments, the 30-record
data file, the OpenAPI contract, and Newman with the HTML reporter.

## One command (Docker)

```bash
docker run -p 8765:8765 -p 8766:8766 -p 8767:8767 ghcr.io/sbparimi/sia-api-kit
```

That is the whole setup. Then import `postman/collection.json` and
`postman/environment.json` from this repo into Postman and start the lessons.

Run the full data-driven suite headlessly (no port mapping needed):

```bash
docker run --rm ghcr.io/sbparimi/sia-api-kit --test          # 30 iterations, 90 assertions, 0 failed
docker run --rm ghcr.io/sbparimi/sia-api-kit --broken --test # broken API: 10 assertions fail
                                                               # (intentional dueAt off-by-one)
```

To keep the HTML/JSON reports, mount a folder:

```bash
docker run --rm -v "$PWD/reports:/kit/reports" ghcr.io/sbparimi/sia-api-kit --test
```

Other commands:

```bash
docker run --rm ghcr.io/sbparimi/sia-api-kit --reset    # reset all lab state to seed data
```

## What's inside

| Piece | Port | What it is |
|---|---|---|
| `servers/library_sandbox.py` | 8765 | Correct Library API (contract v1.1.0) |
| `servers/library_sandbox_broken.py` | 8766 | Same API with an intentional dueAt off-by-one bug, for failure analysis lessons |
| `servers/library_auth_sandbox.py` | 8767 | Auth sandbox: API key, Basic, Bearer, OAuth client-credentials |
| `postman/collection.json` | - | Library Loans data-driven collection |
| `postman/environment.json` / `environment-broken.json` | - | baseUrl for 8765 / 8766 |
| `data/Library-test-data.json` | - | 30 data-driven scenarios (positive, negative, boundary) |
| `openapi/library-api-reviewed.openapi.yaml` | - | Reviewed OpenAPI 3.0.3 contract |
| `start.py` | - | The one command (Python 3 standard library only) |

## No Docker? Python only

The API servers need nothing but Python 3.9+:

```bash
python3 start.py            # start all three APIs; Ctrl+C stops
python3 start.py --test     # needs Node.js 18+ for Newman (installs itself via npx)
python3 start.py --reset
python3 start.py --status
```

## GitHub Codespaces (one click in a browser)

The `.devcontainer` config is included: Code -> Codespaces -> Create, then
`python3 start.py` in the terminal. Ports 8765-8767 forward automatically.
Free tier on personal GitHub accounts.

## Publishing the image (maintainer)

`.github/workflows/publish.yml` builds and pushes on every push to `main`
(and on `v*` tags):

- **GHCR** (`ghcr.io/sbparimi/sia-api-kit`): works with the built-in
  `GITHUB_TOKEN`, zero cost, nothing to configure.
- **Docker Hub**: also publishes when the repo has a `DOCKERHUB_USERNAME`
  variable and a `DOCKERHUB_TOKEN` secret (a Docker Hub access token).

After the first run, anyone runs the course environment with the single
`docker run` command above. GHCR public packages need no login to pull.

## Reusing this kit for a future course

- Replace `postman/collection.json` and drop new data files into `data/`.
- Point `environment.json` at the ports your APIs use; edit `SERVERS` in
  `start.py` if you add or replace API scripts.
- Push to `main`; the workflow rebuilds the image.

## Design notes

- Everything is synthetic, loopback-scoped training data with a fixed clock
  (2026-01-01) and a `POST /lab/reset` on every server, so runs are fully
  reproducible.
- No secrets: the auth sandbox uses training credentials only
  (`lib-key-5f2a`, `svc-reader`/`reader-pass`, `lib-bearer-9c41`,
  `client-reader`/`reader-secret`, `client-admin`/`admin-secret`).
- Newman pins: `newman@6.2.3`, `newman-reporter-htmlextra@1.23.1`, installed
  inside the image at build time so `--test` works offline.
