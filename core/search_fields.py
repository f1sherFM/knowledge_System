"""Portable, case-folded search columns, maintained on domain writes."""
from django.db import models


class FoldedTextField(models.TextField):
    def __init__(self, source, **kwargs):
        self.source = source
        kwargs.update(editable=False, blank=True, default="")
        super().__init__(**kwargs)

    def pre_save(self, model_instance, add):
        value = getattr(model_instance, self.source).casefold()
        setattr(model_instance, self.attname, value)
        return value

    def deconstruct(self):
        name, path, args, kwargs = super().deconstruct()
        kwargs["source"] = self.source
        return name, path, args, kwargs


def include_folded_fields(kwargs, fields):
    if kwargs.get("update_fields") is not None:
        updates = set(kwargs["update_fields"])
        kwargs["update_fields"] = updates | {fold for source, fold in fields if source in updates}
