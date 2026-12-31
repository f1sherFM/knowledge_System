# Knowledge System · NANDE 2.0

**A private, connected notebook for ideas worth revisiting.**

[English](README.md) · [Русский](README.ru.md) · [Quick start](#quick-start) · [Documentation](#documentation)

Knowledge System is the personal knowledge workspace in the NANDE ecosystem. Inspired by linked-note tools, it focuses on one workflow: **capture → connect → revisit**. Write down an idea, link it to related notes, organize a topic into a hub, and find the knowledge again when you need it.

Unlike [Knowledge Base](https://github.com/f1sherFM/knowledge_base), which is the ecosystem's publishing and reference product, Knowledge System is a **single-owner, private notebook**. It is not a public wiki, a team collaboration tool, or a full Obsidian clone.

![Knowledge System 2.0 English workspace, with capture, search, note metrics and a pinned working set](docs/screenshots/workspace-en.webp)

*The running application, using synthetic demonstration notes.*

## Workbench in action

| English | Русский |
| --- | --- |
| [![English note editor](docs/screenshots/editor-en.webp)](docs/screenshots/editor-en.webp) | [![Russian knowledge workspace](docs/screenshots/workspace-ru.webp)](docs/screenshots/workspace-ru.webp) |

[![Mobile workspace, English interface](docs/screenshots/mobile-en.webp)](docs/screenshots/mobile-en.webp)

*Mobile workspace (390 px). [Russian mobile interface](docs/screenshots/mobile-ru.webp).*

The desktop workspace puts quick capture and search first, with a working set of recent, pinned and hub notes. The mobile layout keeps reading and editing in a single column. Both languages ship in the same deployment: switch **RU / EN** in the top navigation without JavaScript. Interface labels, validation, dates and counts are localized; titles, note text, tags and wiki tokens you write are not translated. Language choice is carried by the configured NANDE navigation links. Save or copy an unsaved draft before switching languages.

## What you can do

| Workflow | Features |
| --- | --- |
| Capture | Create and edit standard or hub notes; pin important items, assign comma-separated tags and see a live word count. |
| Connect | Write `[[Note Title]]` in a note to link existing notes. Follow resolved links from the reading page, discover backlinks and review unlinked mentions. |
| Revisit | Browse a paginated note library, hub and tag pages, recently updated notes, newest captures and pinned notes. |
| Find | Search titles, content and tags through Unicode-aware substring matching. Search works with a normal GET form and is progressively enhanced by HTMX. |
| Work safely | Signed note revisions detect stale writes and preserve the submitted draft when another edit wins. The notebook and dashboard summary are protected independently. |

Current scope intentionally excludes a graph visualization, rich Markdown editor, note history, real-time collaboration, comments, AI summaries, semantic search, plugins and federated search.

## Architecture

**Python · Django 6.0 · Django templates · HTMX · SQLite / PostgreSQL · Pillow · WhiteNoise · Gunicorn · Docker**

The interface is server-rendered, with small HTMX enhancements for note forms and search results. The application does not depend on React, Vue or a heavy client-side framework. Domain writes live in services, read/query logic in selectors; views and forms stay thin.

| Module | Responsibility |
| --- | --- |
| `accounts/` | Owner-only authentication, profile and avatar |
| `notes/` | Note creation, editing, pins, immutable slugs and revision guards |
| `links/` | Wiki-link parsing, persistent directed relationships, backlinks and mentions |
| `tags/` | Tag normalization and synchronization |
| `search/` | Bounded note retrieval by title, content and tag |
| `dashboard/` | Notebook overview, counts and previews |
| `core/` | Shared ecosystem navigation, RU/EN language selection, health and protected summary |
| `api/` | Reserved application for future API work |
| `templates/`, `static/`, `locale/` | Server-rendered interface, assets and translations |

The core models are `Profile`, `Note`, `Tag` and `NoteLink`. See [Workbench design decisions](docs/knowledge-workbench-2.0.md) for the visual and architectural boundaries.

## Quick start

Use Python 3.14 (the version exercised by CI) and an isolated local database. To install the 2.0 release:

```bash
git clone --branch main https://github.com/f1sherFM/knowledge_System.git
cd knowledge_System
python -m venv .venv
```

Activate the environment and make a local configuration.

**Windows PowerShell**

```powershell
.\.venv\Scripts\Activate.ps1
Copy-Item .env.example .env
```

**Linux / macOS**

```bash
source .venv/bin/activate
cp .env.example .env
```

The example explicitly enables local development (`DEBUG=True`) and defaults to SQLite. Never use its placeholder signing key in production.

```bash
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
```

Set `NANDE_OWNER_USERNAME` in your local `.env` to the exact username you just created, then start the server:

```bash
python manage.py runserver 127.0.0.1:8102
```

Open [the notebook](http://127.0.0.1:8102/) and sign in. The [Django admin](http://127.0.0.1:8102/admin/) is also available to the owner with normal staff permissions. The port matches the default Knowledge System URL in the ecosystem configuration.

### Owner access

Public registration is closed, including on an empty installation. The operator provisions the owner. If `NANDE_OWNER_USERNAME` is omitted, only a single existing active user can authenticate; zero or multiple active users, or an invalid configured owner, require operator intervention. This rule applies to the app and Django admin. Configure the explicit owner in production and before upgrading an installation with multiple users; no users or notes are deleted or reassigned. Previously signed-in sessions must authenticate again after the owner-backend upgrade.

Existing notes cannot be edited directly in admin. Use **Open guarded note editor** to retain revision/conflict protection. Admin add, browse and delete still require ordinary Django permissions.

## Data and retrieval guarantees

- **Stable note URLs:** slugs are immutable after creation. Duplicate titles are disambiguated within 255 characters; `create` and `hubs` are reserved. Upgrades repair previously unreachable reserved or invalid overlength slugs but retain valid URLs.
- **Unicode tags:** tags preserve the first spelling of a case-insensitive duplicate, have immutable slugs and reject invalid labels or labels longer than 80 characters.
- **Persistent wiki relations:** a new token binds to the oldest matching note other than the source. Its existing binding survives target renames and duplicate titles while the token remains present. Removing and saving the token before adding it again resolves it afresh. Different tokens bound to one target produce a single backlink. Ambiguous historical token groups retain their backlinks until edited; replace them with current titles to choose intended targets. The derived link index is read-only in admin.
- **Unlinked mentions:** deterministic matching checks existing note titles in plain text, excludes the current note and notes already linked, and never creates links automatically.
- **Portable search:** case-folded Unicode substrings are supported on SQLite and PostgreSQL; no stemming or semantic retrieval is implied. Supported writes maintain the search columns, including fixture loads; direct bulk SQL changes bypass that domain path. Browse, tag and search pages show 25 results per page. Home totals count all items, independent of preview length.
- **Write safety:** concurrent edits are guarded; SQLite uses IMMEDIATE write transactions, while PostgreSQL is the preferred multi-worker production database.

## NANDE ecosystem

| Workspace | Role | Default local URL |
| --- | --- | --- |
| [Dev Dashboard](https://github.com/f1sherFM/Dev_Dashboard) | Daily workbench and connected overview | `http://127.0.0.1:8101` |
| **Knowledge System** | Capture, connect and revisit private notes | `http://127.0.0.1:8102` |
| [Knowledge Base](https://github.com/f1sherFM/knowledge_base) | Publish and discover knowledge | `http://127.0.0.1:8103` |
| [Team Task Manager](https://github.com/f1sherFM/Team_Task_Manager) | Projects, workspaces and task execution | `http://127.0.0.1:8104` |

Configure the four origins in [`.env.example`](.env.example): `DEV_DASHBOARD_URL`, `KNOWLEDGE_SYSTEM_URL`, `KNOWLEDGE_BASE_URL`, `TASK_MANAGER_URL`. Each app has its own authentication; the global navigation is not SSO.

### Running all four apps together locally

The single-app quick start above uses `127.0.0.1`. Browser cookies are scoped by hostname, not port, so four independently authenticated Django apps on `127.0.0.1` with different ports can overwrite one another's session cookies. For a combined synthetic-data preview, use distinct loopback addresses on systems that support them. Set the same four URLs in every app's local configuration; keep each app's own allowed hosts and start it on its assigned address and port:

```dotenv
DEV_DASHBOARD_URL=http://127.0.0.11:8101
KNOWLEDGE_SYSTEM_URL=http://127.0.0.12:8102
KNOWLEDGE_BASE_URL=http://127.0.0.13:8103
TASK_MANAGER_URL=http://127.0.0.14:8104
# Knowledge System only:
ALLOWED_HOSTS=127.0.0.12,127.0.0.1,localhost
CSRF_TRUSTED_ORIGINS=http://127.0.0.12:8102
```

```bash
python manage.py runserver 127.0.0.12:8102
```

Open `http://127.0.0.12:8102/`. Loopback alias availability can vary on Windows; use distinct locally mapped hostnames as an alternative and adjust the URLs, allowed hosts and listener addresses consistently. These are development-only addresses, not public deployment settings. Authentication remains independent, and each app needs its own local database.

| Endpoint | Contract |
| --- | --- |
| `GET /healthz/` | Public health and service identity only. |
| `GET /ecosystem/summary/` | Non-cacheable, authenticated notebook counts, recent items and links for Dev Dashboard. |

```bash
curl http://127.0.0.1:8102/healthz/
# {"status": "ok", "service": "knowledge_system"}
```

The summary requires a separate strong random `NANDE_SUMMARY_TOKEN`. Set the corresponding `KNOWLEDGE_SYSTEM_SUMMARY_TOKEN` on Dev Dashboard and configure its summary URL. The consumer sends the token in an HTTPS `Authorization: Bearer <token>` header, never in URLs or browser code. Missing/invalid authorization returns 401; missing service configuration returns 403. Dashboard must display an unavailable state until configured. Do not reuse the signing key. Health and summary machine contracts are locale-independent.

## Production and Docker

Production mode is the default, including in Docker. With `DEBUG=False`, startup fails closed unless a strong `SECRET_KEY` and persistent `DATABASE_URL` are configured. The signing key must be at least 50 characters, unique and stable across restarts. Generate a deployment key with Django's `get_random_secret_key()` helper and store it in the deployment secret configuration, never the repository.

Configure these values in a separately managed environment:

| Variables | Production guidance |
| --- | --- |
| `DEBUG`, `SECRET_KEY` | `False`; provide a generated deployment-specific key. |
| `NANDE_OWNER_USERNAME`, `NANDE_SUMMARY_TOKEN` | Existing active owner; separate summary secret if integrating with Dashboard. |
| `DATABASE_URL` | PostgreSQL recommended; absolute SQLite file on a persistent volume is supported. |
| `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` | Real public hostnames and HTTPS origins. |
| `SECURE_PROXY_SSL_HEADER`, `SECURE_SSL_REDIRECT` | Enable for a correctly configured trusted HTTPS reverse proxy. |
| `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE` | Enable under HTTPS; language cookie follows the session's security setting. |
| `SECURE_HSTS_SECONDS`, `SECURE_HSTS_INCLUDE_SUBDOMAINS`, `SECURE_HSTS_PRELOAD` | Configure for your HTTPS rollout; enable preload only when ready for permanent HTTPS and browser preload submission. |

Build and run with a separately prepared `.env.production` pointing to persistent PostgreSQL. The container runs migrations and collects static assets before Gunicorn starts.

```bash
docker build -t knowledge-system .
docker run --env-file .env.production -v knowledge-media:/app/media -p 8000:8000 knowledge-system

# Alternative: explicitly persist SQLite and uploaded media.
docker run --env-file .env.production -e DATABASE_URL=sqlite:////data/knowledge.sqlite3 \
  -e PORT=8123 -v knowledge-data:/data -v knowledge-media:/app/media -p 8123:8123 knowledge-system
```

Set the public ecosystem URLs to the actual deployment origins. The Gunicorn launcher accepts numeric `PORT` values between 1 and 65535; a custom container command can specify its own listener. WhiteNoise serves static files; serve uploads through the configured production media server.

> Back up the database and uploaded media before upgrades. Existing migrations backfill search/link state and may repair invalid URLs; reversing them does not reconstruct the old invalid slugs. Keep databases and media off the disposable container layer. Do not run `DEBUG=True` on a public deployment.

## Tests and verification

Run against the isolated local configuration from `.env.example`, never production:

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python -m ruff check .
python scripts/check_locales.py --audit-marked
python manage.py test
```

The [CI workflow](.github/workflows/checks.yml) runs Python 3.14 on SQLite and PostgreSQL 16, checking lint, migration drift and the translation catalog. The browser job explicitly opts into real Chromium tests; container smoke tests check failed startup without the database, alternate ports and persistence across container replacements.

To run the browser suite locally:

```bash
python -m pip install playwright==1.66.1
python -m playwright install chromium
KS_TEST_BROWSER=1 DEBUG=True python manage.py test search.test_browser
```

In PowerShell, set the flags before running the final command: `$env:KS_TEST_BROWSER="1"; $env:DEBUG="True"`. The test fixtures are synthetic and do not depend on live NANDE services.

## Documentation

- [Workbench 2.0 UX audit and implementation](docs/knowledge-workbench-2.0.md)
- [Shared NANDE design system](docs/design-system.md)
- [English and Russian localization, maintainer workflow](docs/localization.md)
- [Architecture and contributor guidance](AGENTS.md)
- [Implementation plan](IMPLEMENTATION_PLAN.md)
- [Roadmap](ROADMAP.md)

Planning documents describe future decisions; they are not a list of already implemented features.
