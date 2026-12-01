import pytest

from core.xcount import contains_link, weighted_length


@pytest.mark.parametrize(
    "text, expected",
    [
        ("hello", 5),
        ("line\n\nbreak", 11),
        ("https://example.com/a/very/long/path/indeed?x=1", 23),
        ("go \U0001F680", 5),
        ("\U0001F468‍\U0001F680", 2),  # astronaut: one emoji, three code points
        ("火星", 4),  # CJK counts double
        ("café", 4),  # normalised to NFC first
        ("“quoted” — dash", 15),
    ],
)
def test_weighted_length(text, expected):
    assert weighted_length(text) == expected


@pytest.mark.parametrize("text", ["see nasa.gov", "at https://x.y/z"])
def test_links_are_detected(text):
    assert contains_link(text)


@pytest.mark.parametrize("text", ["Artemis III flies.", "It is 3.5 km wide, e.g. big"])
def test_ordinary_text_is_not_a_link(text):
    assert not contains_link(text)
