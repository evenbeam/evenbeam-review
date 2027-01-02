# Changelog

## 1.1.0

### Changed
- An error is one sentence that says what to do. The log has the details.

### Security
- The model gets every text from outside between marks that the text cannot close, with the rule not to follow it.
- A review comment on GitHub notifies nobody and has no link, picture or HTML. The same event works one time, a large change gets a short answer, and the token writes only comments of a pull request.
- The analyzers see no key and stop at a memory and a time limit.
- A text or a list over the limit gets a 422 before any work starts.
- Current packages: `langchain-core` 1.x and `langchain-ollama` 1.x.


## 1.0.0 (2026-12-22)

### Changed
- Renamed to Evenbeam: the repository and the package are `evenbeam-review` (was `review-lab`). The lab uses `evenbeam_sdk` (was `llmops_common`). The compose service name does not change.
- README: the current API and the Studio nodes, in plain technical English.

