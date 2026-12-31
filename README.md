# Knowledge System

Knowledge System is a backend-first personal knowledge management project inspired by Obsidian-like workflows.

It is not trying to be a full Obsidian clone. The goal of the MVP is a focused, server-rendered knowledge tool for capturing notes, linking ideas, revisiting knowledge, and navigating topics through hubs and relationships between notes.

The project is designed to be:

- useful as a real personal tool
- strong as a Django/backend portfolio project
- clean enough to extend later without overengineering the MVP

## Product Vision

The system is built around a simple workflow:

capture -> connect -> revisit

Instead of treating notes as isolated CRUD records, the MVP already treats a note as part of a growing knowledge base.

The product tries to help answer practical questions such as:

- What do I already know about this topic?
- Which notes connect to this one?
- Which notes act as hubs for a broader theme?
- Which note titles are mentioned but not yet linked?

That is why wiki links, backlinks, hub notes, and unlinked mentions are part of the MVP itself rather than being postponed to a future version.

## MVP Features

Implemented in the current project:

- operator-provisioned owner account, login, logout, and a minimal profile page
- note creation, editing, listing, and detail pages
- immutable auto-generated note slugs
- note types: `standard` and `hub`
- pinned notes
- tag syncing during note create/update
- wiki-link parsing from `[[Note Title]]`
- persisted directed note links
- backlinks on note detail pages
- deterministic unlinked mention detection
- title/content/tag search
- lightweight knowledge overview page
- selective HTMX enhancements for:
  - note create/edit submit flows
  - search result refresh

Explicitly not implemented in the MVP:

- graph visualization
- typed relationships
- note history/versioning
- lifecycle/status systems
- AI summaries
- semantic search
- collaboration/comments
- real-time editing
- plugin architecture

## Why Hub Notes and Unlinked Mentions Are Already in the MVP

This project is meant to feel like a knowledge tool from the start, not a generic notes app with extra features planned for later.

`hub` notes are included in the MVP because they provide thematic entry points across the knowledge base without requiring any extra domain model. They are still normal notes, but they make the system more useful for revisiting topics.

Unlinked mentions are included in the MVP because they support the core value of connection discovery. The implemented behavior stays deliberately lightweight and deterministic: it only checks existing note titles in note content, excludes the current note, and avoids suggesting notes that are already linked explicitly.

## Architecture

The project follows a clear read/write split:

- write workflows live in app-level `services.py`
- read/query logic lives in app-level `selectors.py`
- views stay thin
- forms stay thin
- templates contain presentation only, not business logic

This keeps domain behavior testable and avoids pushing workflow logic into Django views or templates.

Examples in the current MVP:

- `notes/services.py` handles note creation, note update, and pin/unpin workflows
- `tags/services.py` handles deterministic tag normalization and syncing
- `links/services.py` handles wiki-link extraction and link synchronization
- `notes/selectors.py`, `links/selectors.py`, `search/selectors.py`, and `dashboard/selectors.py` centralize read logic

### Core Domain Models

- `Profile`: linked to Django `User`
- `Note`: title, slug, content, note type, pinned flag, timestamps
- `Tag`: simple reusable note tags with immutable slug
- `NoteLink`: directed wiki-style relationship between notes

## Tech Stack

- Python
- Django
- Django templates
- HTMX
- SQLite for local development
- PostgreSQL via `DATABASE_URL` in production
- Pillow for profile avatar support
- Ruff for linting

No React, Vue, or frontend-heavy client architecture is used. The app is intentionally server-rendered with small HTMX improvements where they help.

## Project Structure

```text
accounts/   owner authentication, login/logout, profile
notes/      core note model and note workflows
links/      wiki-link parsing, link persistence, backlinks, unlinked mentions
tags/       tagging support
search/     practical note search
dashboard/  lightweight overview page
core/       reserved for shared utilities
api/        reserved for future integration work, not used by the MVP
templates/  Django templates
static/     CSS and static assets
```

## Key Behavior

### Notes

- Note slugs are generated automatically on creation.
- Note slugs are immutable after creation.
- `note_type` supports `standard` and `hub`.
- Notes can be pinned.

### Tags

- Tags are entered through the note form as a comma-separated input.
- Tag syncing is deterministic and handled through services.
- Tag slugs are generated automatically and remain immutable.

### Wiki Links and Backlinks

- The system parses `[[Note Title]]` references from note content.
- Links are created only for existing notes in the MVP.
- Links are resynced whenever note content changes.
- Each note detail page shows outgoing links and backlinks.

### Unlinked Mentions

- The system checks plain note content for existing note titles.
- Matching is deterministic and title-based.
- The current note is excluded.
- Already linked notes are excluded.
- No links are auto-created.

### Search

The current search supports:

- title matches
- content matches
- tag matches

It stays database-agnostic and does not use PostgreSQL-only search features.

## Overview Page

The home page is intentionally lightweight and note-centric. It helps with revisit and navigation through:

- recent notes
- recently updated notes
- pinned notes
- hub notes

This is intentionally not an analytics dashboard.

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/f1sherFM/knowledge_System.git
cd knowledge_System
```

### 2. Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
python -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Copy `.env.example` to `.env` and adjust values as needed.

Example:

```env
SECRET_KEY=change-me
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost
TIME_ZONE=Asia/Yekaterinburg
# DATABASE_URL=postgresql://user:password@localhost:5432/knowledge_system
```

### 5. Apply migrations

```bash
python manage.py migrate
```

### 6. Provision the notebook owner

```bash
python manage.py createsuperuser
```

This MVP is a **single-owner notebook**, not a shared or multi-tenant workspace.
Public signup is closed, including on an empty installation. Provision the
owner from the operator's terminal, then set `NANDE_OWNER_USERNAME` to their
exact existing username. The same admission policy applies to the app and
Django admin; the owner can use admin only with Django's normal staff permission.
Existing notes are read-only in Django admin: use its **Open guarded note
editor** link to edit a saved note with version/conflict protection. Admin
add, browse and delete retain their normal Django permissions. Forms opened
in the old admin before this upgrade cannot save over newer edits.

If the setting is omitted, only a single existing active user may authenticate.
Zero active accounts, multiple active accounts, or a configured username that
does not identify an active account cannot sign in until the operator explicitly
provisions or selects the intended owner. Existing users and notes are retained;
the setting does not reassign any notes or delete any accounts. If upgrading an
existing installation with multiple users, set the intended owner before
restarting. Previously signed-in sessions must authenticate again after the
backend change. Keep the explicit owner configured in production.

### 7. Run the development server

```bash
python manage.py runserver
```

Open:

- app: [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
- admin: [http://127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/)

## Database Strategy

The project follows an environment-driven database setup:

- local development defaults to SQLite
- if `DATABASE_URL` is provided, Django uses that database instead
- production is intended to use PostgreSQL

This keeps local setup simple while preserving a realistic deployment path.

The MVP intentionally avoids PostgreSQL-only features so the application remains practical in both environments.

With `DEBUG=False`, missing `DATABASE_URL` is a startup error. Use PostgreSQL
for multi-worker deployments, or explicitly point SQLite at an absolute file
on a persistent volume (never the disposable container layer). SQLite uses
IMMEDIATE write transactions to serialize domain writes; high write concurrency
is better served by PostgreSQL.

### Retrieval and linking guarantees

- Note URLs remain immutable across edits. Duplicate titles are disambiguated
  with a numeric suffix (within 255 characters). `create` and `hubs` are
  reserved routes. An upgrade repairs only previously unreachable reserved
  slugs and invalid overlength slugs; old valid URLs keep their meaning.
- Tag input supports Unicode, retains the first spelling of a case-insensitive
  duplicate and validates each label before saving. Existing tags keep their
  URLs. Labels longer than 80 characters or without a usable slug are rejected.
- A new `[[Title]]` reference binds to the oldest matching note other than the
  source. That binding survives duplicate-title edits and target renames for
  as long as the original token stays in the source. Remove and save the token
  before adding it again to resolve it afresh. Different tokens bound to one
  target produce one backlink. Admin note creation also synchronizes links.
  The derived link index is read-only in admin; edit the source note body to
  change its relationships.
  On upgrade, uniquely identifiable historical tokens retain their persisted
  targets, even if the target was already renamed. When several old edges or
  tokens cannot be paired unambiguously, their existing backlinks remain as
  a group while all those tokens are present. Editing/removing a token in
  that group resolves the remaining unbound tokens against current titles;
  replace them with the current titles to choose the intended targets.
- Search uses case-folded Unicode substrings in titles, bodies and tag names
  on both databases, not language-specific stemming. Case-folded columns are
  maintained by supported note/tag writes and reconstructed on fixture load.
  Direct bulk SQL changes to text fields bypass the domain write path.
  Browse, tag and search pages show 25 results at a time; the home totals count
  every hub/pin, independently of the shorter previews.

## Service Readiness

The app includes a lightweight health endpoint for deployment checks:

```bash
curl http://127.0.0.1:8000/healthz/
```

Expected response:

```json
{"status": "ok", "service": "knowledge_system"}
```

Production-oriented runtime support includes:

- environment-driven settings through `.env`
- PostgreSQL support through `DATABASE_URL`
- WhiteNoise static file serving
- Gunicorn runtime for Linux deployment
- Docker image and entrypoint
- automatic `migrate` and `collectstatic` during container startup

Important production environment variables:

```env
SECRET_KEY=<generated-secret>
DEBUG=False
NANDE_OWNER_USERNAME=<existing-owner-username>
NANDE_SUMMARY_TOKEN=<separate-knowledge-system-summary-secret>
ALLOWED_HOSTS=knowledge.example.com,127.0.0.1
CSRF_TRUSTED_ORIGINS=https://knowledge.example.com
DATABASE_URL=postgresql://user:password@postgres:5432/knowledge_system
SECURE_PROXY_SSL_HEADER=True
SECURE_SSL_REDIRECT=True
SECURE_HSTS_SECONDS=31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS=True
SECURE_HSTS_PRELOAD=False
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
```

Production mode is the default, including in the Docker image. Generate a
unique deployment key with Django's `get_random_secret_key()` helper and store it
in the deployment's secret configuration (never commit it). Replace the
placeholder above; missing, blank, weak and development-marked signing keys
abort startup before migrations/HTTP service. Keep the key stable across restarts
and replica deployments. Use `DEBUG=True` only for intentional local development
or isolated tests, not on a network-facing deployment.

### NANDE integration

`/healthz/` remains public and only returns the service identity and status.
`/ecosystem/summary/` contains private notebook activity and requires the
service-specific `NANDE_SUMMARY_TOKEN`. Configure a dedicated random secret for
Knowledge System; on Dev Dashboard set `KNOWLEDGE_SYSTEM_SUMMARY_TOKEN` to the
same value. The consumer sends it in the HTTPS `Authorization: Bearer <token>`
header. Do not reuse the signing key, embed credentials in URLs or send the
token to the browser. The summary returns JSON 401 if authentication is missing
or invalid, JSON 403 if no service token is configured, and the original JSON
summary on successful authentication. Summary responses are not cacheable.
Configure both sides together; until then the Dashboard should show this
summary as unavailable, not anonymous metrics.

Set `SECURE_HSTS_PRELOAD=True` only after the production domain is permanently served over HTTPS and is ready for browser preload submission.

Build and run with Docker (the example uses a separately prepared production environment file):

```bash
docker build -t knowledge-system .
# DATABASE_URL in .env.production points to a persistent PostgreSQL service.
docker run --env-file .env.production -v knowledge-media:/app/media -p 8000:8000 knowledge-system

# Alternative: explicitly persist the SQLite file and uploaded media across replacements.
docker run --env-file .env.production -e DATABASE_URL=sqlite:////data/knowledge.sqlite3 \
  -e PORT=8123 -v knowledge-data:/data -v knowledge-media:/app/media -p 8123:8123 knowledge-system
```

Back up the notebook database and uploaded media before upgrades. The first
upgrade backfills search columns and link bindings and may repair invalid URLs.
Rolling migrations back will not reconstruct the old invalid slugs. The default
Gunicorn launcher honors numeric `PORT` values between 1 and 65535; a custom
container command can specify its own listener. The media volume persists
uploads; serve production media through your configured media server.

## Running Checks and Tests

Project checks (using the explicitly local configuration from `.env.example`):

```bash
python manage.py check
```

Linting:

```bash
python -m ruff check .
```

Full default discovery, including the `core` contracts:

```bash
python manage.py test
```

CI runs full discovery on Python 3.14 with SQLite and PostgreSQL 16 as well as
lint, Django checks, and migration drift checks. The browser cases run in a
separate required job with Playwright/Chromium; without the explicit switch
they are skipped. The PostgreSQL suite exercises independent concurrent writes.
For the browser job locally:

```bash
python -m pip install playwright==1.66.1
python -m playwright install chromium
KS_TEST_BROWSER=1 DEBUG=True python manage.py test search.test_browser
```

A separate image smoke job checks startup without DB configuration, the
nondefault listener and persisted notebook data across container replacement.
Tests use synthetic data; none depend on live NANDE services.

## Screenshots

Suggested portfolio screenshots to add later:

- overview page
- note detail page with outgoing links, backlinks, and unlinked mentions
- hub notes listing
- search results
- note create/edit flow

If you add screenshots, place them in a dedicated folder such as `docs/screenshots/` and update this section with embedded images.

## Roadmap Context

The repository includes planning documents for later evolution:

- `AGENTS.md`
- `IMPLEMENTATION_PLAN.md`
- `ROADMAP.md`

The current README describes the implemented MVP only. Future roadmap ideas such as richer relationship models, analytics, or broader ecosystem features should not be read as already shipped behavior.

## Portfolio Review Notes

For a reviewer, the most important aspects of this project are:

- the note-centric product framing
- the read/write architecture with services and selectors
- deterministic wiki-link and unlinked-mention behavior
- selective HTMX use without turning the app into a JS-heavy system
- SQLite-to-PostgreSQL deployment strategy
- practical test coverage around domain workflows and invariants
