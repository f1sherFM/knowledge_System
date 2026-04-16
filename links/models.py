from django.db import models


class NoteLink(models.Model):
    from_note = models.ForeignKey(
        "notes.Note",
        on_delete=models.CASCADE,
        related_name="outgoing_note_links",
    )
    to_note = models.ForeignKey(
        "notes.Note",
        on_delete=models.CASCADE,
        related_name="incoming_note_links",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["from_note", "to_note"],
                name="unique_note_link_pair",
            ),
        ]
        ordering = ["from_note__title", "to_note__title"]

    def __str__(self) -> str:
        return f"{self.from_note} -> {self.to_note}"
