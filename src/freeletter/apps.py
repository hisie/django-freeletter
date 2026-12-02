from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class FreeletterConfig(AppConfig):
    name = "freeletter"
    label = "freeletter"
    verbose_name = "Freeletter"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self) -> None:
        from freeletter import block_forms
        from freeletter.blocks import BlockType, register_block_type

        register_block_type(
            BlockType(
                slug="html",
                label=str(_("Free content")),
                template_name="freeletter/blocks/html.html",
                requires_object=False,
            )
        )
        for slug, label, form_class in (
            ("header", _("Header"), block_forms.HeaderBlockForm),
            ("intro", _("Introduction"), block_forms.IntroBlockForm),
            ("feature", _("Feature"), block_forms.FeatureBlockForm),
        ):
            register_block_type(
                BlockType(
                    slug=slug,
                    label=label,
                    template_name=f"freeletter/blocks/{slug}.html",
                    requires_object=False,
                    form_class=form_class,
                )
            )
