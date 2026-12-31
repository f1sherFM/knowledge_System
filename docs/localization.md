# Knowledge System: English and Russian UI

NANDE Workbench supports English (EN) and Russian (RU) in the same deployment.
Use the language buttons in the global navigation, with or without JavaScript.
The current app keeps the preference in Django's language cookie; links between
the four configured NANDE apps carry only the selected language. Query filters
and login continuation are preserved when switching. As with other navigation,
switching language reloads the current page; save or copy unsaved note text first.

The browser's preferred supported language is used before an explicit choice.
The English interface remains the source catalog. The Russian catalog includes
all marked notebook UI text, labels, accessible names, form choices, validation,
messages, counts with Russian declensions, and HTML error pages. Users' note
titles, content, wiki tokens, tag names, and database identifiers never change.
The health and ecosystem summary JSON contracts retain their original English
status/metric values, and authorization remains independent of locale.
The Django-provided admin uses its own built-in translations; technical model
metadata and API protocol names are not renamed.

## Maintaining translations

Russian source: `locale/ru/LC_MESSAGES/django.po`. Its compiled GNU catalog
`django.mo` is tracked to avoid installing gettext in production or Docker.
To check that the compiled catalog matches the translated source and every marked
project string has a translation:

```sh
python scripts/check_locales.py --audit-marked
```

After updating the PO, regenerate its runtime catalog:

```sh
python scripts/check_locales.py --compile --audit-marked
```

New UI text uses Django `translate`/`blocktranslate` and Python gettext. Use a
complete message rather than concatenating fragments and use count-based plural
forms; Russian has three plural forms. JavaScript word count uses translated
data attributes and browser `Intl.PluralRules`. The English source remains
available as fallback. No new runtime dependency or database migration is needed.

## Verification

- `python manage.py test core.test_i18n`: guest language selection, safe redirect,
  CSRF, persisted owner routes, plural forms, stable machine payload and stale
  edit protection.
- Opt in to the real Chromium suite:
  `KS_TEST_BROWSER=1 python manage.py test search.test_browser`. The bilingual
  test covers both languages, narrow/desktop layouts, query retention and language
  switch on native/HTMX journeys.
- Normal CI also runs the translation catalog verifier.

