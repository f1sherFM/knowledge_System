# Knowledge System 2.0: private notebook workbench

The goal is to make capturing, finding, connecting and revisiting knowledge faster, not to turn the notebook into a second public Knowledge Base. The original Workbench shipped with English product copy; the current branch also supports Russian (see [localization](localization.md)). The visual framework follows `design-system.md`, with the shared NANDE app strip and amber notebook accent.

## UX audit and implementation

| Before | Workbench 2.0 |
|---|---|
| Repeated stacked marketing panels / giant hero | Direct capture/search, exact note/hub/pin counts, recently updated working list first, secondary pinned/hub/newest contexts |
| Header duplicates Home, no direct hubs/capture | Active local desktop rail, wrapped mobile links, direct New note, Notes, Hubs, Search and Profile; native links and CSRF logout |
| Four unrelated note card layouts | Shared compact row partial in library, hubs, tags and search; titles, note type, pin, tags, updated time, edit, exact result/page counts; real next actions in empty states |
| Reading shows technical slug, plain wiki tokens and detached links below | Readable editorial body, links/backlinks/possible mentions rail, timestamps, actionable inline wiki anchors from existing stable `NoteLink.source_titles` bindings (legacy groups remain literal) |
| Generic form, all controls vertically stacked, edit Cancel loses context | Writing panel, separate organization controls and wiki-link help, explicit checkbox, field error IDs, local word count, cancel back to existing note; native and HTMX form paths retained |
| Navigation sticky/clipped on narrow screens | Shared static mobile ecosystem grid, wrapping local links, responsive one-column reading/capture, 44px main touch controls, skip/main landmark, keyboard focus, readable body width |
| New hub flow requires manually picking a type | Hub CTA preselects valid Hub choice; bound POST remains authoritative |

## Architectural and privacy boundaries

- Django templates and HTMX stay the only UI architecture. Local JS updates a count and focuses error fields; it does not persist or send any draft.
- Server-side selectors own counts and link resolution. Link rendering never rematches a title and never marks raw note HTML as safe. It preserves text, whitespace and literal unresolved/ambiguous tokens, and uses the existing slug route with Django autoescaping.
- No new schemas, migrations, data export/API changes, external dependencies or network requests. Owner authentication, summary authorization, CSRF, optimistic revision signing and conflict repair remain in place. Search keeps its bounded pagination, debounce, native GET and HX partial behavior. Existing ecosystem host configuration is used unchanged; no cross-product authentication or guessed routes.
- Login keeps its established default Profile redirect and honors Django's filtered `next` flow.

## Acceptance/reproduction

Run locally using a new SQLite database (never an existing/production database):

```sh
DEBUG=true python manage.py test
DEBUG=true python manage.py check
DEBUG=true python manage.py makemigrations --check --dry-run
ruff check .
# Browser job: install Playwright + Chromium first
DEBUG=true KS_TEST_BROWSER=1 python manage.py test search.test_browser
# Optional fixture-only screenshots
DEBUG=true KS_TEST_BROWSER=1 KS_UX_SCREENSHOTS=/tmp/ks-ux python manage.py test search.test_browser.NoteBrowserTests.test_workbench_responsive_navigation_and_capture
```

The browser suite exercises 320/390/768/1440 viewports across workspace/library/reading/edit/search with a 255-character title, actual clicked wiki link, skip/focus, word count, pinned capture and HTMX validation/search/pagination. Server tests cover owner-only workspace, counted state, renamed/duplicate title binding, escaped HTML, legacy ambiguous link literal, validation/preserved draft/cancel and hub preselection. Existing stale edit and authorization suites remain required; the PostgreSQL and container suites run in CI.

## Future decisions (not implied by visual redesign)

Full Markdown/rich editor, graph, version history, collaboration, lifecycle, autosave/persisted drafts, global federated search and cross-product SSO are intentionally not implemented. Those require separate privacy and product decisions. Production deployment, live data migration and owner's real notebook usability remain outside this branch's isolated testing.
