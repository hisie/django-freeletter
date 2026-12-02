"""Pluggable issue-block types.

freeletter itself only knows about one block type ("html", free-form
content) — it has no idea what any other kind of content might be. A
host project (or a separate integration package) can register further
block types here, each pointing at its own template and knowing how to
resolve its own `content_object`; freeletter's IssueBlock model just
stores a block_type slug plus a generic (content_type, object_id) pointer
and defers rendering to whatever's registered. This is what lets an issue
mix free content with, say, a blog post or a product card, without
freeletter needing to know what either of those is.

A block type that needs more than free content declares a plain Django form
(`form_class`) for its settings. Whoever edits the block fills in that form,
the cleaned values are stored in IssueBlock.options (see serialize_options),
and the block's template gets them back as `options`. A type that has to look
things up before rendering subclasses BlockType and extends get_context().

Registration happens in an AppConfig.ready() (see apps.py), the same
"import side effects happen at app-loading time" shape Django itself uses
for signal receivers — not at import time of this module, so app-loading
order doesn't matter.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, time
from decimal import Decimal
from typing import Any

from django import forms
from django.db.models import Model, QuerySet
from django.template.loader import render_to_string
from django.utils.functional import Promise


@dataclass(frozen=True)
class BlockType:
    slug: str
    label: str | Promise  # a lazy translation is fine
    template_name: str
    # Whether this block type needs a content_object resolved via the
    # generic (content_type, object_id) pair — False for "html", which
    # carries its own content directly on IssueBlock.
    requires_object: bool = True
    # The block's own settings, as a plain Django form; None if it has none.
    form_class: type[forms.Form] | None = None

    def get_context(self, block: Any, context: dict[str, Any]) -> dict[str, Any]:
        """What the block's template is rendered with. `context` holds
        `request` and, when an email is being sent, `subscriber`."""
        return {
            **context,
            "block": block,
            "object": block.content_object if self.requires_object else None,
            "options": block.options,
        }

    def render(self, block: Any, context: dict) -> str:
        return render_to_string(self.template_name, self.get_context(block, context))


_registry: dict[str, BlockType] = {}


def register_block_type(block_type: BlockType) -> None:
    _registry[block_type.slug] = block_type


def get_block_type(slug: str) -> BlockType:
    return _registry[slug]


def get_registered_block_types() -> list[BlockType]:
    return list(_registry.values())


def is_registered(slug: str) -> bool:
    return slug in _registry


def serialize_options(form: forms.Form) -> dict[str, Any]:
    """A valid block form's cleaned data as what IssueBlock.options stores:
    JSON values only, model instances as their primary keys (several of them in
    the order they were submitted), empty values left out."""
    options: dict[str, Any] = {}
    for name, value in form.cleaned_data.items():
        field = form.fields[name]
        if isinstance(field, forms.ModelMultipleChoiceField):
            value = _keys_as_submitted(form, name, value)
        elif isinstance(value, Model):
            value = value.pk
        elif isinstance(value, (date, time, Decimal)):
            value = str(value)
        if value not in (None, "", []):
            options[name] = value
    return options


def _keys_as_submitted(form: forms.Form, name: str, objects: Iterable[Model]) -> list[Any]:
    getlist = getattr(form.data, "getlist", None)
    submitted = getlist(form.add_prefix(name)) if getlist else []
    position = {value: index for index, value in enumerate(submitted)}
    keys = [obj.pk for obj in objects]
    return sorted(keys, key=lambda key: position.get(str(key), len(position)))


def objects_in_order(queryset: QuerySet[Any], keys: Iterable[Any] | None) -> list[Any]:
    """The objects of `queryset` with these primary keys, in that order; the
    ones that no longer exist (or the queryset filters out) are skipped."""
    wanted = list(keys or [])
    found = queryset.in_bulk(wanted)
    return [found[key] for key in wanted if key in found]
