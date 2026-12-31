from notes.selectors import (
    get_hub_notes,
    get_pinned_notes,
    get_recent_notes,
    get_recently_updated_notes,
)


def get_home_overview(*, recent_limit: int = 6, secondary_limit: int = 5) -> dict[str, object]:
    recent_notes = list(get_recent_notes()[:recent_limit])
    recently_updated_notes = list(get_recently_updated_notes()[:recent_limit])
    pinned_notes = list(get_pinned_notes()[:secondary_limit])
    hub_notes = list(get_hub_notes()[:secondary_limit])

    return {
        "note_count": get_recent_notes().count(),
        "recent_notes": recent_notes,
        "recently_updated_notes": recently_updated_notes,
        "pinned_notes": pinned_notes,
        "hub_notes": hub_notes,
        "pinned_count": get_pinned_notes().count(),
        "hub_count": get_hub_notes().count(),
    }
