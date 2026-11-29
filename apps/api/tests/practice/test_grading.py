import dataclasses
import string

import pytest
from hypothesis import given
from hypothesis import strategies as st

from app.modules.content.service import Item
from app.modules.practice import grading

FILL = Item(
    id="A2-T-01-P02",
    unit_id="A2-T-01",
    version=1,
    type="fill",
    prompt="I ___ (write) the tests yesterday.",
    source=None,
    options=(),
    audience=None,
    answer="wrote",
    accept=("did write",),
    explain_vi="write → wrote.",
)
CHOOSE = dataclasses.replace(FILL, type="choose", prompt="We ___ the release last Friday.", answer="shipped")
REWRITE = dataclasses.replace(
    FILL,
    type="rewrite",
    prompt="Fix the tense.",
    source="Yesterday I deploy the new version.",
    answer="Yesterday I deployed the new version.",
    accept=("I deployed the new version yesterday.",),
)
QUOTES = {
    "'": [
        "'",
        "\N{RIGHT SINGLE QUOTATION MARK}",
        "\N{LEFT SINGLE QUOTATION MARK}",
        "\N{MODIFIER LETTER APOSTROPHE}",
    ],
    '"': ['"', "\N{LEFT DOUBLE QUOTATION MARK}", "\N{RIGHT DOUBLE QUOTATION MARK}"],
}
words = st.text(alphabet=string.ascii_letters + string.digits + "-", min_size=1, max_size=8)
sentences = st.lists(words, min_size=1, max_size=5).map(" ".join)
spaces = st.text(alphabet=" \t\n\N{NO-BREAK SPACE}", max_size=3)
finals = st.text(alphabet=".!?", max_size=3)


@given(text=st.text(max_size=60))
def test_br29_normalise_is_idempotent(text: str) -> None:
    once = grading.normalise(text)

    assert grading.normalise(once) == once


@given(sentence=sentences, before=spaces, after=spaces, final=finals, upper=st.booleans())
def test_br29_d47_normalise_ignores_case_spaces_and_final_punctuation(
    sentence: str, before: str, after: str, final: str, upper: bool
) -> None:
    noisy = before + (sentence.upper() if upper else sentence).replace(" ", "  ") + final + after

    assert grading.normalise(noisy) == grading.normalise(sentence)


@given(left=words, right=words, apostrophe=st.sampled_from(QUOTES["'"]), quote=st.sampled_from(QUOTES['"']))
def test_br29_normalise_ignores_the_apostrophe_and_quote_style(
    left: str, right: str, apostrophe: str, quote: str
) -> None:
    assert grading.normalise(f"{left}{apostrophe}{right}") == grading.normalise(f"{left}'{right}")
    assert grading.normalise(f"{quote}{left}{quote}") == grading.normalise(f'"{left}"')


def test_br29_normalise_keeps_inner_punctuation() -> None:
    assert grading.normalise("  We\N{RIGHT SINGLE QUOTATION MARK}re   DONE, ok?! ") == "we're done, ok"


@given(item=st.sampled_from([FILL, CHOOSE, REWRITE]), final=finals, upper=st.booleans())
def test_br29_l10_the_answer_is_right_and_an_accepted_variant_is_also(
    item: Item, final: str, upper: bool
) -> None:
    def styled(text: str) -> str:
        return (text.upper() if upper else text) + final

    assert grading.grade(item, styled(item.answer)) == "right"
    assert grading.grade(item, styled(item.accept[0])) == "also"


@given(answer=sentences)
def test_br29_d27_another_answer_is_wrong_for_choose_and_fill_and_check_for_rewrite(answer: str) -> None:
    for item in (FILL, CHOOSE, REWRITE):
        known = {grading.normalise(text) for text in (item.answer, *item.accept)}
        if grading.normalise(answer) in known:
            continue
        expected = "check" if item.type == "rewrite" else "wrong"
        assert grading.grade(item, answer) == expected


@pytest.mark.parametrize(
    ("item", "sentence"),
    [
        (FILL, "I wrote the tests yesterday."),
        (CHOOSE, "We shipped the release last Friday."),
        (REWRITE, "Yesterday I deployed the new version."),
        (dataclasses.replace(CHOOSE, prompt="Pick one.", answer="Sure."), "Sure."),
        (dataclasses.replace(FILL, prompt="___ (be) you free?", answer="Are"), "Are you free?"),
        (
            dataclasses.replace(FILL, prompt="Thanks for ___ (fix) it.", answer=r"fix\1ing"),
            r"Thanks for fix\1ing it.",
        ),
    ],
)
def test_l10_full_sentence_fills_the_blank_and_drops_the_hint(item: Item, sentence: str) -> None:
    assert grading.full_sentence(item) == sentence


@given(total=st.integers(min_value=1, max_value=10), data=st.data())
def test_br28_d26_a_run_passes_exactly_at_80_percent(total: int, data: st.DataObject) -> None:
    right = data.draw(st.integers(min_value=0, max_value=total))

    assert grading.passed(right, total) == (right / total >= 0.8)


@pytest.mark.parametrize(("right", "total"), [(1, 1), (2, 2), (3, 3), (4, 5), (8, 10)])
def test_d26_small_runs_need_every_answer_or_four_in_five(right: int, total: int) -> None:
    assert grading.passed(right, total)
    assert not grading.passed(right - 1, total)
