from core.search_fields import FoldedTextField, include_folded_fields
from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _
from django.db import models
from django.utils.text import slugify


class Tag(models.Model):
    name = models.CharField(max_length=80)
    name_fold = FoldedTextField("name")
    slug = models.SlugField(allow_unicode=True, max_length=80, unique=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name

    def save(self, *args, **kwargs):
        include_folded_fields(kwargs, [("name", "name_fold")])
        if self.pk:
            original_slug = type(self).objects.filter(pk=self.pk).values_list("slug", flat=True).first()
            if original_slug and self.slug != original_slug:
                raise ValidationError(_("Slug is immutable after creation."))
        elif not self.slug:
            self.slug = self.generate_unique_slug()

        super().save(*args, **kwargs)

    def generate_unique_slug(self) -> str:
        base_slug = slugify(self.name, allow_unicode=True)[:80] or "tag"
        slug = base_slug
        counter = 2

        while type(self).objects.filter(slug=slug).exists():
            suffix = f"-{counter}"
            slug = base_slug[:80 - len(suffix)] + suffix
            counter += 1

        return slug
