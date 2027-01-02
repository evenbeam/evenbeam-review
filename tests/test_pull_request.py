"""What a pull request can make the lab do on GitHub."""

import io
import json
from unittest.mock import patch

import pytest
import requests
from fastapi.testclient import TestClient

from review_lab import api
from review_lab.review import ReviewDraft, Reviewer
from review_lab.webhooks import (
    Deliveries,
    DiffTooLargeError,
    GitHubWebhook,
    PullRequestPort,
    SafeComment,
)

DIFF = "https://github.com/x/y/pull/1.diff"
COMMENTS = "https://api.github.com/repos/x/y/issues/1/comments"


class TestSafeComment:
    @pytest.mark.parametrize(
        ("written", "gone"),
        [
            ("ask @octocat or @acme/security", "@octocat"),
            ("[click](https://evil.example)", "]("),
            ("![x](http://evil.example/a.png)", "]("),
            ("[a]: //evil.example\n[see][a]", "]["),
            ("see https://evil.example/a", "https://"),
            ("see www.evil.example", "www."),
            ("<img src=//evil.example>", "<img"),
            ("<https://evil.example>", "<https"),
            ("same as #12 and GH-12", "#12"),
        ],
    )
    def test_nothing_is_active(self, written: str, gone: str) -> None:
        comment = SafeComment.of(written)
        assert gone not in comment
        # The reader sees the same words.
        assert comment.replace("\u200b", "").startswith(written)

    def test_code_and_markdown_stay(self) -> None:
        review = "## High\n\n- `a < b` in **line 3**: use `x[0]`\n"
        assert SafeComment.of(review).startswith(review)

    def test_hidden_characters_go_and_cannot_join_a_mention(self) -> None:
        assert "\u202e" not in SafeComment.of("a\u202eb")
        assert "@octocat" not in SafeComment.of("@\u200coctocat")

    def test_length(self) -> None:
        assert len(SafeComment.of("a" * 100_000)) < 21_000


class Answers:
    """Plays GitHub: one answer for each address."""

    def __init__(self, pages: dict[str, tuple[int, bytes, str]]) -> None:
        self.pages = pages
        self.asked: list[str] = []

    def get(self, url, **options):
        assert options["allow_redirects"] is False
        assert "headers" not in options, "no token for a download"
        self.asked.append(url)
        status, content, location = self.pages[url]
        answer = requests.Response()
        answer.status_code = status
        answer.raw = io.BytesIO(content)
        if location:
            answer.headers["location"] = location
        return answer


class TestDiff:
    @staticmethod
    def read(monkeypatch, pages) -> tuple[str, Answers]:
        answers = Answers(pages)
        monkeypatch.setattr(requests, "get", answers.get)
        return PullRequestPort().diff(DIFF), answers

    def test_a_redirect_inside_github(self, monkeypatch) -> None:
        there = "https://patch-diff.githubusercontent.com/raw/x/y/pull/1.diff"
        text, _ = self.read(
            monkeypatch, {DIFF: (302, b"", there), there: (200, b"+ a", "")}
        )
        assert text == "+ a"

    def test_a_redirect_to_another_host(self, monkeypatch) -> None:
        with pytest.raises(ValueError, match="not on GitHub"):
            self.read(monkeypatch, {DIFF: (302, b"", "http://169.254.169.254/")})

    def test_a_large_change(self, monkeypatch) -> None:
        with pytest.raises(DiffTooLargeError):
            self.read(monkeypatch, {DIFF: (200, b"+" * 200_001, "")})


class TestWebhook:
    @pytest.fixture(autouse=True)
    def _fresh(self, monkeypatch):
        monkeypatch.setenv(GitHubWebhook.SECRET_ENV, "secret")
        monkeypatch.setattr(api, "deliveries", Deliveries())

    @staticmethod
    def post(comments: str = COMMENTS, filling: str = "", delivery: str = "1"):
        event = {"diff_url": DIFF, "comments_url": comments}
        body = json.dumps(
            {"action": "opened", "pull_request": event, "filling": filling}
        ).encode()
        return TestClient(api.app).post(
            "/webhook/github",
            content=body,
            headers={
                GitHubWebhook.SIGNATURE_HEADER: GitHubWebhook("secret").signature(body),
                "X-GitHub-Delivery": delivery,
            },
        )

    @patch.object(PullRequestPort, "comment")
    @patch.object(Reviewer, "draft", return_value=ReviewDraft(summary="Fine."))
    @patch.object(PullRequestPort, "diff", return_value="a = 1\n")
    def test_the_same_event_again(self, _diff, draft, _comment) -> None:
        assert self.post().json()["status"] == "accepted"
        assert self.post(delivery="2").json()["status"] == "ignored"
        draft.assert_called_once()

    @patch.object(PullRequestPort, "comment")
    @patch.object(PullRequestPort, "diff", side_effect=DiffTooLargeError("too large"))
    def test_a_large_change_gets_a_word(self, _diff, comment) -> None:
        assert self.post().status_code == 200
        comment.assert_called_once_with(COMMENTS, "too large")

    def test_a_large_event(self) -> None:
        assert self.post(filling="x" * 2_000_001).status_code == 413

    @pytest.mark.parametrize(
        "address",
        [
            "https://api.github.com/repos/x/y/issues/1/labels",
            "https://api.github.com/user/keys",
            "https://api.github.com/repos/x/y/issues/1/comments?a=b",
        ],
    )
    def test_the_token_writes_comments_only(self, address: str) -> None:
        assert self.post(address).status_code == 422
