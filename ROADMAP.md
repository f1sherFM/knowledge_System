# Knowledge System Roadmap

This file tracks the intended evolution of Knowledge System as a personal, Obsidian-inspired knowledge tool.

The roadmap is meant to guide development in a disciplined way.
It should help preserve product clarity, architecture boundaries, and versioning discipline.

---

## Product Direction

Knowledge System is a personal knowledge management system built around:

- notes
- wiki links
- backlinks
- tags
- search
- hub / MOC notes
- practical retrieval and navigation

It is not meant to become a feature-dump clone of Obsidian.
The roadmap should preserve that focus.

---

## MVP

### Goal

Build a genuinely useful linked-note system that supports capturing, connecting, and revisiting knowledge.

### MVP Scope

- notes
- `[[wikilinks]]`
- backlinks
- tags
- search
- hub / MOC notes
- unlinked mentions
- selective HTMX improvements where useful
- lightweight overview / recent notes if it remains note-centric

### Notes

The MVP should already feel like a real knowledge tool,
not just a notes CRUD app.

Hub notes and unlinked mentions are intentionally part of the MVP because they significantly improve the usefulness of the system without requiring advanced future layers.

---

## Released

### v0.1.0 - MVP

Shipped scope:

- accounts, signup, login, logout, and profile
- notes with immutable slugs
- note types: standard and hub
- tags and tag pages
- wiki links with persisted `NoteLink` rows
- backlinks on note detail
- deterministic unlinked mentions
- title/content/tag search
- pinned notes
- lightweight overview page
- selective HTMX improvements for note save and search refresh
- MVP workflow-oriented test coverage

Notes:

This release establishes the first portfolio-ready and genuinely usable version of Knowledge System.
It is intentionally note-centric and avoids roadmap features that would expand the product before the core linked-note workflow is proven.

---

## Planned

### Guiding Structure

- MVP → build the linked note system
- v0.2.x → deepen relationships
- v0.3.x → add note history
- v0.4.x → add note lifecycle / maturity
- v0.5.x → engineering hardening and product strengthening

---

## v0.2.x — Relationship Layer Expansion

Goal:
Strengthen note relationships beyond plain wiki links, while keeping the knowledge model understandable.

### v0.2.0 — Typed Relationships
- add typed note-to-note relationships
- examples:
  - related to
  - depends on
  - example of
  - continuation of

### Constraints
- no relationship graph engine
- no auto-generated semantic relationship guessing
- no scoring logic
- relationship types should remain explicit and understandable

### Notes
This should deepen the meaning of links,
not replace the simplicity of wiki-link based navigation.

---

## v0.3.x — Note History / Versioning

Goal:
Make note evolution visible without turning the system into a full document versioning platform.

### v0.3.0 — Lightweight History
- store simple note history snapshots
- allow access to previous note versions
- make note evolution inspectable

### Constraints
- no complex diff engine in the first history release
- no collaborative editing
- no branching/version tree concepts

### Notes
This should help the user see how notes evolve over time,
not turn the project into a document editing platform.

---

## v0.4.x — Note Lifecycle / Maturity

Goal:
Allow the system to represent how developed or stable a note is.

### v0.4.0 — Note Status / Lifecycle
Possible statuses:
- seed
- draft
- refined
- evergreen
- archived

### Constraints
- no automatic lifecycle transitions
- no scoring logic
- no “knowledge quality engine”

### Notes
This layer should help the user understand note maturity,
not create productivity gamification.

---

## v0.5.x — Engineering & Product Strengthening

Goal:
Strengthen the project as both a product and a portfolio artifact.

### v0.5.0 — Observability
- basic structured logging
- optional Sentry integration
- clearer production error visibility

### v0.5.1 — Performance Pass
- `select_related` / `prefetch_related` audit
- selector optimization
- obvious query duplication cleanup

### v0.5.2 — Documentation / API Surface
- improve README and architecture docs
- document routes and key user flows
- optional API/schema work only if API becomes a real product need

---

## Maybe Later

These are possible future ideas, but not committed roadmap items:

- graph visualization
- smarter unresolved link handling
- typed hub behaviors
- relationship browsing UI improvements
- orphan note views
- pinned note improvements
- recent activity views

These should only be added if they remain structurally simple.

---

## Not Planned Yet

- AI summaries
- semantic search
- embeddings/vector search
- collaboration / shared workspaces
- comments
- reminders / notifications
- calendar sync
- attachments/files
- plugin system
- real-time editing

---

## Versioning Philosophy

Use versions honestly:

- MVP = first useful linked-note system
- v0.2.x = relationship expansion
- v0.3.x = history capability
- v0.4.x = note maturity/lifecycle
- v0.5.x = engineering/product hardening

Do not mix:

- small polish changes
- major capability layers
- speculative future systems

---

## Update Policy

When planning future work:

- append new releases here
- keep versioning disciplined
- describe each release by goal, scope, and notes
- avoid mixing small polish releases with major capability jumps
- preserve the note-centric nature of the product
