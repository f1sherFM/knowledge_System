from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _
from django.db import IntegrityError, models, router, transaction

from core.search_fields import FoldedTextField, include_folded_fields
from django.utils.text import slugify


class Note(models.Model):
    class NoteType(models.TextChoices):
        STANDARD = "standard", "Standard"
        HUB = "hub", "Hub"

    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True, editable=False)
    content = models.TextField(blank=True)
    title_fold = FoldedTextField("title")
    content_fold = FoldedTextField("content")
    note_type = models.CharField(
        max_length=20,
        choices=NoteType.choices,
        default=NoteType.STANDARD,
    )
    tags = models.ManyToManyField("tags.Tag", blank=True, related_name="notes")
    is_pinned = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at", "title"]

    def __str__(self) -> str:
        return self.title

    def save(self, *args, **kwargs):
        include_folded_fields(kwargs, [("title", "title_fold"), ("content", "content_fold")])
        using = kwargs.get("using") or router.db_for_write(type(self), instance=self)
        rows = type(self).objects.using(using)
        if self.pk:
            original = rows.filter(pk=self.pk).values_list("slug", flat=True).first()
            if original and self.slug != original:
                raise ValidationError(_("Slug is immutable after creation."))
        if not self._state.adding or self.slug:
            return super().save(*args, **kwargs)

        base = slugify(self.title) or "note"
        limit = self._meta.get_field("slug").max_length
        counter = 1
        while True:
            suffix = "" if counter == 1 else f"-{counter}"
            self.slug = base[:limit - len(suffix)] + suffix
            counter += 1
            if self.slug in {"create", "hubs"} or rows.filter(slug=self.slug).exists():
                continue
            try:
                # The unique constraint, not the pre-check, arbitrates two writers.
                with transaction.atomic(using=using):
                    return super().save(*args, **kwargs)
            except IntegrityError:
                if not rows.filter(slug=self.slug).exists():
                    raise
