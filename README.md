<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/evenbeam/evenbeam/main/docs/brand/evenbeam-logo-dark.svg">
    <img alt="Evenbeam" src="https://raw.githubusercontent.com/evenbeam/evenbeam/main/docs/brand/evenbeam-logo.svg" height="48">
  </picture>
</p>

# evenbeam-review

> Part of **[Evenbeam](https://github.com/evenbeam/evenbeam)**: open-source platform to build, evaluate and safely ship LLM agents.

_Formerly LLMOps Studio._

**Reviews Python code with static analyzers and one model call: the analyzers find the exact issues, the model writes the comment and adds what they miss.**

## How a review works

1. `bandit` finds security issues, `pylint` finds style issues and an AST check finds nested loops (O(n²)).
2. One model call gets the code and these findings as facts. It answers in a fixed JSON shape: a Markdown `summary` and its own `findings`.
3. The lab checks the answer. An answer outside the JSON shape gives HTTP 502, not a partial review.
4. Each finding has `severity`, `agent` (security, style or performance), `line`, `rule`, `message` and `source` (`bandit`, `pylint`, `ast` or `llm`).
5. Langfuse traces the model call when its keys are set.

## API

| Method and path | Function |
|---|---|
| `POST /review` | `code_snippet`, `model` and optional `instructions` (rules of a team, after the system prompt; they do not change the output format). |
| `POST /webhook/github` | A pull request event of GitHub: the lab reviews the diff and writes a comment. |
| `GET /health` | Liveness. |

## In Evenbeam

The Review page of evenbeam-ui shows the findings by line. The Workflow Studio nodes are `code_review` and `code_review_set`. The `code` gate suite of Evenbeam sends the prompt of the agent version as `instructions`.

## Webhook security

`/webhook/github` accepts only events that GitHub signed.

1. Make a random secret, for example with `openssl rand -hex 32`.
2. Put the secret in the webhook settings of the GitHub repository (content type `application/json`).
3. Set the same secret in `GITHUB_WEBHOOK_SECRET`.

| Condition | Result |
|---|---|
| `GITHUB_WEBHOOK_SECRET` is not set | 503. The endpoint refuses all events. |
| `X-Hub-Signature-256` is missing or wrong | 401. |
| The diff URL or the comments URL is not a GitHub HTTPS URL | 422. The lab does not send `GITHUB_TOKEN` to other hosts. |

For `GITHUB_TOKEN`, make a *fine-grained* token with an end: **one** repository, and only the permission **Pull requests: read and write**. Do not use a classic token: it opens every repository of its owner. The title, the diff and the texts of a pull request come from other people, so the lab writes them without links and mentions.

The lab compares the HMAC-SHA256 of the raw body in constant time. The review runs in a background task, thus GitHub gets a fast answer.

## Run alone

```bash
pip install -e ".[dev]"
export OLLAMA_HOST=http://localhost:8080 LLM_API_KEY=<gateway key>
uvicorn review_lab.api:app --reload --port 8005
```

All model calls go through [evenbeam-gateway](https://github.com/evenbeam/evenbeam-gateway). In the platform stack, the compose profile `lab-review` starts the lab (`make up STACK="core ollama lab-review"`). The API docs are at `http://localhost:8005/docs`.

## Tests

```bash
pytest -q
```

The tests use fakes for the model and the stores. They need no GPU and no model server.

## License

Evenbeam is licensed under the Apache License 2.0. Versions released before 2026-12-21 were published under the MIT License. See [LICENSE](LICENSE) and [NOTICE](NOTICE).

The lab runs `pylint` (GPL-2.0-or-later) only as a separate program with `subprocess` and reads its JSON output. The lab does not import `pylint`, and this repository does not contain its code. The `pylint` license applies to the installed `pylint` package, not to this repository. When `pylint` is not installed, the review continues and the style step reports the error. `bandit` is licensed under Apache-2.0.

## Trademarks

The Evenbeam name and logo are not licensed under Apache 2.0 and may not be used to endorse or name derived products without permission.
