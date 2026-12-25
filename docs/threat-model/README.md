# Threat model status
Review required. Assess source authorization, malicious retrieved content, prompt injection, fabricated citations, source/tenant leakage, secrets, outbound egress and unbounded cost. Use synthetic approved sources.

## Implemented in the first slice (mock-tested only)

| Risk | Control | Test |
|---|---|---|
| Unauthorised source | Source ID must be on the approved list or it is quarantined | `tests/unit/test_screening.py` |
| Prompt injection in a source | Pattern match on normalised text (NFKC, hidden characters removed, whitespace collapsed) in every source text field quarantines the source; text is data and never an instruction | `tests/unit/test_screening.py`, `test_verify.py` |
| Fabricated citation | Every citation, including those on an inference, must name an approved, unquarantined source ID and version that contains a quote of at least 12 characters that shares at least 2 content terms and a third of the claim's content terms; otherwise the claim is unsupported. Every figure in a claim must also appear in its quotes, written the same way; inferences skip that check. 'Supported' means quote present and related, not true: negation, a swapped subject, a changed unit and figures written as words are not caught. An inference with no citation is published with its label | `tests/unit/test_verify.py` |
| Stale or conflicting evidence | Flagged and kept; conflicts are never deduplicated away, and a claim that cites a duplicate still carries the conflict. Staleness is an exact time difference; future-dated or unparseable dates are quarantined | `tests/unit/test_screening.py`, `test_verify.py` |
| Forged report lines | Untrusted strings are rendered on one line with control and line-break characters removed | `tests/unit/test_report.py` |
| Unbounded cost | Round, call, retry and simulated-time limits; a call whose projected input cost passes the time cap is refused, and output of a call that overshoots it is discarded. When a run stops early (round cap, limit, failed model) claims verified in a completed round are still published and unverified ones are withheld and listed; with no completed round there are no claims | `tests/unit/test_supervisor.py` |

The injection filter is a small pattern list. It will miss paraphrased attacks, other languages and homoglyphs. It also hits some benign text (for example "The system prompt latency is 40ms" or "Do not ignore the above rules"); such sources are quarantined, so it fails closed. Emoji variation selectors and joiners count as hidden-character runs, and a text with more than 8 runs (`MAX_HIDDEN_RUNS`) is quarantined. Approval is by source ID only: any version of an approved ID is accepted. There is no source-authorisation service, tenant isolation, secrets handling or egress control yet, because nothing leaves the process.
