"""The settings forms of the built-in block types. The block's picture, when it
has one, is IssueBlock.image, not a field here."""

from __future__ import annotations

from django import forms
from django.core.validators import RegexValidator
from django.utils.functional import Promise
from django.utils.translation import gettext_lazy as _

# A link written by an editor: a full address, a page of this site or a mailbox.
validate_link = RegexValidator(
    r"^(https?://|mailto:|/(?!/))",
    _("Use an address starting with http://, https://, / or mailto:."),
)


def _line(label: str | Promise, **kwargs: object) -> forms.CharField:
    return forms.CharField(label=label, required=False, max_length=255, **kwargs)  # type: ignore[arg-type]


def _text(label: str | Promise) -> forms.CharField:
    widget = forms.Textarea(attrs={"rows": 3})
    return forms.CharField(label=label, required=False, widget=widget)  # type: ignore[arg-type]


class HeaderBlockForm(forms.Form):
    """The opening of an issue: a short line above a title, a sentence and a button."""

    eyebrow = _line(_("Line above the title"))
    title = _line(_("Title"))
    text = _text(_("Text"))
    button_label = _line(_("Button label"))
    button_url = _line(_("Button link"), validators=[validate_link])


class IntroBlockForm(forms.Form):
    """A greeting, followed by the subscriber's name when there is one, and a few lines."""

    greeting = _line(_("Greeting"), help_text=_("The subscriber's name is added after it."))
    text = _text(_("Text"))


class FeatureBlockForm(forms.Form):
    """A picture beside a short piece of text with a link."""

    eyebrow = _line(_("Line above the title"))
    title = _line(_("Title"))
    text = _text(_("Text"))
    link_label = _line(_("Link label"))
    link_url = _line(_("Link"), validators=[validate_link])
