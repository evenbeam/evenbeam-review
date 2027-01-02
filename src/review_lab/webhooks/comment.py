"""The text of a model as a GitHub comment that can do nothing."""

import re
import unicodedata
from typing import ClassVar


class SafeComment:
    """The author of a pull request can talk to the model through the code.
    So the answer notifies nobody (``@name``), links to nothing, shows no
    picture and has no HTML. An invisible space breaks each of these; the
    words stay as they are."""

    MAX_LENGTH: ClassVar[int] = 20_000
    FOOTER: ClassVar[str] = "\n\n---\n*Review by Evenbeam review-lab.*"
    CUT: ClassVar[str] = "\n\n(The review was longer. The rest is not here.)"
    GAP: ClassVar[str] = "\u200b"
    # Each one is cut after its first group.
    ACTIVE: ClassVar[re.Pattern[str]] = re.compile(
        r"(@)(?=\w)"  # a person or a team
        r"|(#)(?=\d)|(\bGH)(?=-\d)"  # another issue
        r"|(\])(?=[(\[:])"  # a link, a picture, the target of a link
        r"|(<)(?=\S)"  # HTML, or an address in brackets
        r"|(\b[a-z][a-z0-9+.-]*:)(?=//)|(\bwww)(?=\.)",  # a bare address
        re.IGNORECASE,
    )

    @classmethod
    def of(cls, review: str) -> str:
        text = "".join(filter(cls._is_visible, review))
        if len(text) > cls.MAX_LENGTH:
            text = text[: cls.MAX_LENGTH] + cls.CUT
        return cls.ACTIVE.sub(lambda found: found.group(0) + cls.GAP, text) + cls.FOOTER

    @staticmethod
    def _is_visible(char: str) -> bool:
        """Without invisible characters: they can hide or turn a text."""
        return char in "\n\t" or unicodedata.category(char) not in {"Cc", "Cf"}
