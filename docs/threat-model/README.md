# Threat model status
Review required. Assess source authorization, malicious retrieved content, prompt injection, fabricated citations, source/tenant leakage, secrets, outbound egress and unbounded cost. Use synthetic approved sources.

## Implemented in the first slice (mock-tested only)

| Risk | Control | Test |
|---|---|---|
| Unauthorised source | Source ID must be on the approved list or it is quarantined | `tests/unit/test_screening.py` |
| Prompt injection in a source | Pattern match quarantines the source; text is data and never an instruction | `tests/unit/test_screening.py`, `test_verify.py` |
| Fabricated citation | Quote must appear in the cited source ID and version, or the claim is unsupported | `tests/unit/test_verify.py` |
| Stale or conflicting evidence | Flagged and kept; conflicts are never deduplicated away | `tests/unit/test_screening.py` |
| Unbounded cost | Round, call, retry and simulated-time limits; failure closes with no claims | `tests/unit/test_supervisor.py` |

The injection filter is a small pattern list. It will miss paraphrased attacks. There is no source-authorisation service, tenant isolation, secrets handling or egress control yet, because nothing leaves the process.
