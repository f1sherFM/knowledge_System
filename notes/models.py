from django.core.exceptions import ValidationError
from django.db import models
from django.utils.text import slugify


class Note(models.Model):
    class NoteType(models.TextChoices):
        STANDARD = "standard", "Standard"
        HUB = "hub", "Hub"

    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True, editable=False)
    content = models.TextField(blank=True)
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
        if self.pk:
            original_slug = type(self).objects.filter(pk=self.pk).values_list("slug", flat=True).first()
            if original_slug and self.slug != original_slug:
                raise ValidationError("Slug is immutable after creation.")
        elif not self.slug:
            self.slug = self.generate_unique_slug()

        super().save(*args, **kwargs)

    def generate_unique_slug(self) -> str:
        base_slug = slugify(self.title) or "note"
        slug = base_slug
        counter = 2

        while type(self).objects.filter(slug=slug).exists():
            slug = f"{base_slug}-{counter}"
            counter += 1

        return slug
