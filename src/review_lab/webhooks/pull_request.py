"""Reads the change of a pull request and writes the comment."""

import logging
import os
from typing import ClassVar
from urllib.parse import urljoin

import requests

from .comment import SafeComment
from .github import GitHubWebhook

logger = logging.getLogger(__name__)


class DiffTooLargeError(ValueError):
    """A change that no model call can hold."""


class PullRequestPort:
    MAX_DIFF_BYTES: ClassVar[int] = 200_000
    MAX_REDIRECTS: ClassVar[int] = 3
    TIMEOUT_S: ClassVar[int] = 30
    TOO_LARGE: ClassVar[str] = (
        "This change is too large for an automatic review. Split it into smaller ones."
    )

    def diff(self, url: str) -> str:
        """Without the token, and only from GitHub, also after a redirect."""
        for _ in range(self.MAX_REDIRECTS + 1):
            if not GitHubWebhook.is_diff_url(url):
                raise ValueError("the diff is not on GitHub")
            with requests.get(
                url, timeout=self.TIMEOUT_S, stream=True, allow_redirects=False
            ) as answer:
                if answer.is_redirect:
                    url = urljoin(url, answer.headers["location"])
                    continue
                answer.raise_for_status()
                return self._text(answer)
        raise ValueError("too many redirects")

    def comment(self, url: str, review: str) -> None:
        token = os.getenv("GITHUB_TOKEN")
        if not token:
            logger.warning("GITHUB_TOKEN is not set: the review was not posted")
            return
        answer = requests.post(
            url,
            json={"body": SafeComment.of(review)},
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
            },
            timeout=self.TIMEOUT_S,
            allow_redirects=False,
        )
        if answer.status_code != 201:
            logger.error("GitHub did not take the comment: %d", answer.status_code)

    def _text(self, answer: requests.Response) -> str:
        content = b""
        for part in answer.iter_content(16_384):
            content += part
            if len(content) > self.MAX_DIFF_BYTES:
                raise DiffTooLargeError(self.TOO_LARGE)
        return content.decode("utf-8", errors="replace")
