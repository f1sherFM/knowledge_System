from django.apps import AppConfig


class CoreConfig(AppConfig):
    name = "core"

    def ready(self):
        # Older fixtures contain no derived text. Raw saves skip Field.pre_save.
        from django.db.models.signals import post_save
        from notes.models import Note
        from tags.models import Tag

        def restore_folds(sender, instance, raw, using, **kwargs):
            if raw:
                fields = [f for f in sender._meta.fields if isinstance(f, FoldedTextField)]
                sender.objects.using(using).filter(pk=instance.pk).update(
                    **{f.name: getattr(instance, f.source).casefold() for f in fields}
                )

        from .search_fields import FoldedTextField

        for model in (Note, Tag):
            post_save.connect(restore_folds, sender=model, weak=False, dispatch_uid=f"restore-folds-{model._meta.label}")
