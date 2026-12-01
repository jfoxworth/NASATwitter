import pytest
from conftest import FakeClient, reply

from core import xcount
from core.errors import GenerationError
from core.generate import TEXT_BUDGET, generate_post


def test_link_is_appended_and_counted(item, article):
    client = FakeClient(reply("We have arrived.", "Hello, asteroid."))
    result = generate_post(item, article, "excited", client)
    assert result.post == f"We have arrived.\n\n{item.link}"
    assert result.alternatives == [f"Hello, asteroid.\n\n{item.link}"]
    assert result.char_count == len("We have arrived.") + 2 + 23
    assert (result.tone, result.type, result.text_source) == (
        "excited",
        "news",
        "article",
    )


def test_tone_and_article_reach_the_model(item, article):
    client = FakeClient(reply("Fine."))
    generate_post(item, article, "snarky", client)
    prompt = client.calls[0]["messages"][0]["content"]
    assert "Tone: snarky" in prompt and article.text in prompt


def test_text_at_the_budget_gives_exactly_280(item, article):
    text = "a" * TEXT_BUDGET
    result = generate_post(item, article, "calm", FakeClient(reply(text)))
    assert result.char_count == xcount.MAX_LENGTH


def test_too_long_is_retried_with_feedback(item, article):
    client = FakeClient(reply("a" * 300), reply("Short."))
    result = generate_post(item, article, "calm", client)
    assert result.post.startswith("Short.")
    assert "over the budget" in client.calls[1]["messages"][0]["content"]


def test_fitting_alternative_is_used_without_a_retry(item, article):
    client = FakeClient(reply("a" * 300, "Short one."))
    result = generate_post(item, article, "calm", client)
    assert result.post.startswith("Short one.") and len(client.calls) == 1


def test_drafts_with_web_addresses_are_rejected(item, article):
    client = FakeClient(reply("More at nasa.gov"), reply("No address."))
    result = generate_post(item, article, "calm", client)
    assert result.post.startswith("No address.")


def test_gives_up_instead_of_truncating(item, article):
    client = FakeClient(*[reply("a" * 300)] * 3)
    with pytest.raises(GenerationError):
        generate_post(item, article, "calm", client)
    assert len(client.calls) == 3


def test_refusal_is_an_error(item, article):
    client = FakeClient(reply("x", stop_reason="refusal"))
    with pytest.raises(GenerationError, match="declined"):
        generate_post(item, article, "calm", client)
