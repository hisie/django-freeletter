import pytest
from django import forms
from django.core import mail
from django.http import QueryDict

from freeletter.block_forms import HeaderBlockForm
from freeletter.blocks import (
    BlockType,
    objects_in_order,
    register_block_type,
    serialize_options,
)
from freeletter.emails import send_issue_email
from freeletter.models import Issue, IssueBlock, Subscriber

pytestmark = pytest.mark.django_db


class SettingsForm(forms.Form):
    title = forms.CharField(required=False)
    day = forms.DateField(required=False)
    issue = forms.ModelChoiceField(queryset=Issue.objects.all(), required=False)
    issues = forms.ModelMultipleChoiceField(queryset=Issue.objects.all(), required=False)


def _issue(slug):
    return Issue.objects.create(title=slug, slug=slug)


def test_options_are_json_values_with_models_as_keys_in_the_submitted_order():
    first, second = _issue("first"), _issue("second")
    data = QueryDict(mutable=True)
    data["day"] = "2026-12-02"
    data["issue"] = str(first.pk)
    data.setlist("issues", [str(second.pk), str(first.pk)])
    form = SettingsForm(data)
    assert form.is_valid(), form.errors

    assert serialize_options(form) == {
        "day": "2026-12-02",
        "issue": first.pk,
        "issues": [second.pk, first.pk],
    }


def test_objects_come_back_in_the_stored_order_and_missing_ones_are_skipped():
    first, second = _issue("first"), _issue("second")

    assert objects_in_order(Issue.objects.all(), [second.pk, 999, first.pk]) == [second, first]
    assert objects_in_order(Issue.objects.all(), None) == []


def test_a_block_is_rendered_with_its_options_and_the_recipient():
    register_block_type(
        BlockType(
            slug="greeting",
            label="Greeting",
            template_name="freeletter_test/greeting_block.html",
            requires_object=False,
        )
    )
    issue = _issue("issue")
    IssueBlock.objects.create(issue=issue, block_type="greeting", options={"word": "Hola"})
    subscriber = Subscriber.objects.create(email="a@example.com", name="Ana", is_confirmed=True)

    send_issue_email(issue, subscriber)

    assert "Hola Ana" in mail.outbox[0].alternatives[0][0]


def _render(block_type, options, **context):
    block = IssueBlock(block_type=block_type, options=options)
    return block.render(context).strip()


@pytest.mark.parametrize("block_type", ["header", "intro", "feature"])
def test_a_built_in_block_with_nothing_written_renders_nothing(block_type):
    assert _render(block_type, {}) == ""


def test_the_intro_greets_by_name_only_when_there_is_one():
    ana = Subscriber(email="a@example.com", name="Ana")

    assert "Hola, Ana:" in _render("intro", {"greeting": "Hola"}, subscriber=ana)
    assert "Hola:" in _render("intro", {"greeting": "Hola"})


def test_the_header_shows_its_button_only_with_both_label_and_link():
    options = {"title": "Otoño", "button_label": "Ver", "button_url": "/blog/"}

    assert '<a href="/blog/">Ver</a>' in _render("header", options)
    assert "<a " not in _render("header", {"title": "Otoño", "button_label": "Ver"})


@pytest.mark.parametrize(
    "link, valid",
    [
        ("https://example.com", True),
        ("/blog/", True),
        ("javascript:alert(1)", False),
        ("//x", False),
    ],
)
def test_links_written_by_an_editor_are_checked(link, valid):
    assert HeaderBlockForm({"button_url": link}).is_valid() is valid
