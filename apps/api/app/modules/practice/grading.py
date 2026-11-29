import re
import unicodedata
from typing import Literal

from app.modules.content.service import Item

Outcome = Literal["right", "also", "wrong", "check"]
RIGHT: frozenset[Outcome] = frozenset({"right", "also"})
PASS_SHARE = (4, 5)
APOSTROPHES = (
    "\N{LEFT SINGLE QUOTATION MARK}\N{RIGHT SINGLE QUOTATION MARK}\N{SINGLE LOW-9 QUOTATION MARK}"
    "\N{SINGLE HIGH-REVERSED-9 QUOTATION MARK}\N{PRIME}\N{MODIFIER LETTER APOSTROPHE}"
)
DOUBLE_QUOTES = (
    "\N{LEFT DOUBLE QUOTATION MARK}\N{RIGHT DOUBLE QUOTATION MARK}\N{DOUBLE LOW-9 QUOTATION MARK}"
    "\N{DOUBLE HIGH-REVERSED-9 QUOTATION MARK}"
)
QUOTES = str.maketrans({**dict.fromkeys(APOSTROPHES, "'"), **dict.fromkeys(DOUBLE_QUOTES, '"')})
FINAL_PUNCTUATION = re.compile(r"[\s.!?]+$")
BLANK = re.compile(r"___(?: \([^)]*\))?")


def normalise(text: str) -> str:
    folded = unicodedata.normalize("NFKC", unicodedata.normalize("NFKC", text).casefold())
    collapsed = " ".join(folded.translate(QUOTES).split())
    return FINAL_PUNCTUATION.sub("", collapsed)


def grade(item: Item, answer: str) -> Outcome:
    given = normalise(answer)
    if given == normalise(item.answer):
        return "right"
    if given in {normalise(accepted) for accepted in item.accept}:
        return "also"
    return "check" if item.type == "rewrite" else "wrong"


def full_sentence(item: Item) -> str:
    if item.type == "rewrite" or not BLANK.search(item.prompt):
        return item.answer
    return BLANK.sub(lambda _: item.answer, item.prompt, count=1)


def passed(right: int, total: int) -> bool:
    share, whole = PASS_SHARE
    return total > 0 and right * whole >= total * share
