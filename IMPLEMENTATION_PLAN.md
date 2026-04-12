# Knowledge System — Implementation Plan

## General Development Philosophy

The project must be implemented incrementally.

Do NOT generate the whole system at once.

Build it in small, stable vertical slices:

implement  
→ validate  
→ stabilize  
→ continue

Each phase must leave the project in a working state.

---

## Development Rules

During implementation:

- do NOT skip ahead to future phases
- do NOT introduce speculative abstractions
- do NOT build advanced PKM features before the MVP core is stable
- keep architecture consistent with AGENTS.md
- keep the product note-centric, not dashboard-centric

The MVP should prove that the system is genuinely useful for capturing, linking, and revisiting knowledge.

---

# Phase 1 — Project Bootstrap

## Goal

Create the Django project and shared infrastructure.

## Tasks

- initialize Django project `knowledge_system`
- create base apps:
  - accounts
  - notes
  - links
  - tags
  - search
  - dashboard
  - api
  - core

- configure:
  - settings.py
  - env loading
  - database switching (SQLite locally / PostgreSQL via DATABASE_URL in production)
  - static/media
  - templates directory
  - auth redirects

- add dependencies:
  - Django
  - dj-database-url or equivalent
  - HTMX support
  - Pillow if profile/avatar stays available
  - Ruff

- set up:
  - base.html
  - layout skeleton
  - minimal homepage
  - `.env.example`
  - `requirements.txt`
  - `.gitignore`

## Validation Goal

At the end of this phase:

- project boots successfully
- all apps exist
- routing/templates/static are wired
- `python manage.py check` passes
- migrations run successfully

---

# Phase 2 — Accounts / Authentication

## Goal

Implement authentication and profile foundation.

## Tasks

- add Profile model
- add auto-create signal
- register Profile in admin
- implement:
  - signup
  - login
  - logout
- create:
  - auth templates
  - minimal profile page

## Validation Goal

At the end of this phase:

- user can register/login/logout
- profile auto-creates
- profile page works
- auth flow is stable

---

# Phase 3 — Notes Domain Core

## Goal

Implement the core Note model and basic note workflows.

## Tasks

- create Note model
- add slug generation
- add note_type field with MVP values:
  - standard
  - hub
- add `is_pinned`
- register admin

- implement:
  - `notes/services.py`
  - `notes/selectors.py`

### Services
- `create_note(...)`
- `update_note(...)`
- `pin_note(...)`
- `unpin_note(...)`

### Selectors
- `get_note_by_slug(...)`
- `get_recent_notes(...)`
- `get_hub_notes(...)`
- `get_pinned_notes(...)`

- build views/templates:
  - note list
  - note detail
  - create note
  - edit note

## Validation Goal

At the end of this phase:

- notes can be created and updated
- slug generation works
- slug remains immutable
- hub notes can be created
- pinned notes can be marked/unmarked

---

# Phase 4 — Tags

## Goal

Implement tag support for notes.

## Tasks

- create Tag model
- register admin
- decide note ↔ tag relationship structure
- implement:
  - `tags/services.py`
  - `tags/selectors.py`

### Services
- `sync_note_tags(...)`

### Selectors
- `get_note_tags(...)`
- `get_notes_by_tag(...)`

- extend note create/edit flow to support tags
- build:
  - tag page
  - note display of tags

## Validation Goal

At the end of this phase:

- notes can be tagged
- tags display correctly
- tag pages show related notes

---

# Phase 5 — Wiki Links / Link Sync

## Goal

Implement wiki-link parsing and NoteLink persistence.

## Tasks

- create NoteLink model
- enforce unique (`from_note`, `to_note`)
- register admin if useful

- implement:
  - `links/services.py`
  - `links/selectors.py`

### Services
- `sync_note_links(...)`
- optionally `rebuild_note_links(...)` if needed internally

### Selectors
- `get_note_links(...)`
- `get_note_backlinks(...)`

- add parsing logic for `[[...]]`
- sync links whenever note content changes

## Important Rules

- keep parser deterministic
- do NOT build heuristic-heavy logic
- do NOT auto-create missing notes in MVP unless explicitly approved later
- link against existing notes only

## Validation Goal

At the end of this phase:

- wiki links are parsed from note content
- NoteLink rows are created/updated correctly
- backlinks work
- link sync remains stable on note updates

---

# Phase 6 — Search

## Goal

Implement practical note retrieval.

## Tasks

- create `search/selectors.py`

### Selector
- `search_notes(...)`

Search must support:
- title
- content
- tags

- build:
  - search form
  - results page or integrated search page

## Important Rules

- keep search simple
- do NOT introduce advanced search engines or database-specific features yet
- keep the project SQLite-compatible for local development

## Validation Goal

At the end of this phase:

- search works for title/content/tags
- search results are useful and stable

---

# Phase 7 — Backlinks in UI

## Goal

Make linked knowledge visible in the note experience.

## Tasks

- extend note detail page to show:
  - links from this note
  - backlinks to this note

- keep UI readable and simple
- do not overload note pages

## Validation Goal

At the end of this phase:

- note detail clearly shows outgoing links
- note detail clearly shows backlinks
- linked navigation is practical

---

# Phase 8 — Hub / MOC Notes

## Goal

Make hub notes practically useful.

## Tasks

- ensure `note_type = hub` is usable in UI
- create hub note filtering / overview
- optionally add:
  - dedicated hub notes list
  - stronger visual distinction on detail page

## Important Rules

- hub notes are still regular notes
- do NOT add special graph UI
- do NOT overcomplicate hub rendering

## Validation Goal

At the end of this phase:

- hub notes are easy to create
- hub notes are easy to find
- hub notes are useful as thematic entry points

---

# Phase 9 — Unlinked Mentions

## Goal

Detect likely missing note connections.

## Tasks

- implement `get_unlinked_mentions(...)` in `links/selectors.py`
- compare note content against existing note titles
- expose possible unlinked mentions on note detail page

## Important Rules

- keep this deterministic
- use simple title-based detection
- do NOT introduce AI, embeddings, fuzzy heuristics, or semantic matching
- keep it understandable and predictable

## Validation Goal

At the end of this phase:

- notes can display likely unlinked mentions
- output is understandable and not noisy

---

# Phase 10 — HTMX Enhancement Pass

## Goal

Improve UX where it clearly helps.

## Good HTMX use cases

- quick note save/update flow
- partial note refresh after save
- search refresh
- backlink/unlinked mention block refresh if useful

## Important Rules

- use HTMX selectively
- do NOT rebuild the app as HTMX-first everywhere
- do NOT add complex JavaScript
- preserve thin views and service/selector boundaries

## Validation Goal

At the end of this phase:

- UX feels smoother
- no architecture boundaries are broken

---

# Phase 11 — Lightweight Dashboard / Overview

## Goal

Add a useful knowledge overview without turning the product into a dashboard-heavy app.

## Possible Scope

- recent notes
- pinned notes
- hub notes
- recently updated notes

Optional later:
- notes without backlinks

## Important Rules

- keep this minimal
- the product is note-centric
- dashboard must remain a read layer

## Validation Goal

At the end of this phase:

- there is a useful landing/overview page
- it helps with revisit/navigation
- it does not overshadow note flows

---

# Phase 12 — Testing

## Goal

Add workflow-oriented test coverage.

## Priority Areas

- note creation/update
- slug immutability
- tag syncing
- wiki-link parsing
- backlink retrieval
- unlinked mention detection
- search
- hub note filtering
- pinned notes
- key HTMX flows if added

## Testing Philosophy

Prioritize:

1. service tests
2. selector tests
3. major note flow tests

Avoid excessive cosmetic HTML testing.

---

# Phase 13 — Documentation / Polish

## Goal

Make the project portfolio-ready.

## Tasks

- write README
- explain product vision
- explain architecture
- document tech stack
- document setup and run instructions
- add screenshots
- explain why hub notes and unlinked mentions are part of MVP
- document SQLite/PostgreSQL strategy

## Validation Goal

At the end of this phase:

- project is understandable to a reviewer
- setup is reproducible
- architecture decisions are clear

---

# Optional Later Phases (Not MVP)

These belong to later roadmap stages, not the initial MVP:

- typed relationships
- note history / lightweight versioning
- note lifecycle/status
- graph visualization
- semantic search
- AI features
- advanced analytics
- collaboration

---

# Commit Discipline

Recommended commit flow:

- `feat: bootstrap project`
- `feat: implement accounts`
- `feat: implement notes core`
- `feat: implement tags`
- `feat: implement wiki links`
- `feat: implement search`
- `feat: add backlinks UI`
- `feat: implement hub notes`
- `feat: add unlinked mentions`
- `feat: enhance note UX with HTMX`
- `feat: add knowledge overview`
- `test: add workflow tests`
- `docs: finalize README`

Use small, self-contained commits wherever practical.

---

# Final Reminder

The goal is NOT to build a fake Obsidian clone.

The goal is to build:

- a real personal knowledge tool
- a clean backend-first product
- a useful note-linking system
- a strong portfolio project

A smaller but stable and useful MVP is better than a feature-heavy unfinished system.