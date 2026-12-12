# C8: manuscript verifier acceptance

The checker found both known leaked HTML comments in one archived rebuttal. It raised no false flags on the 10 checked artifacts, including the reviewer reply with a revision phrase and the public rebuttal. All 20 seeded checks passed.

| Level | Known positives | True positives | False flags | Missed in scope | Unexamined |
| --- | ---: | ---: | ---: | ---: | ---: |
| Findings | 2 | 2 | 0 | 0 | 0 |
| Artifacts | 1 | 1 | 0 | 0 | 0 |

**Corpus:** Four v1 archive outputs, three R4 manuscript/rebuttal outputs, and three public manuscript examples. Nine artifacts were clean. The earlier [paired-case report](../../report.md#b-observed-objective-defects) identified the two triage comments; raw-source inspection confirmed the locations and checked the other in-scope patterns. The archived outputs predate the verifier, but the known-positive case informed development. This was a fixed acceptance check, not a blind evaluation or a population error-rate estimate.

**Seeds:** Injected comment, local path and Results revision narration all failed hygiene. The same phrase in a Rebuttal section and literals in code passed. The cosmetic check accepted formatting-only changes and rejected a changed number. The inventory preserved `−0.42` → `−0.43` with U+2212 and reported no multiset change when group values were swapped, while explicitly warning that this does not establish semantic or group-assignment preservation.

Review seeds covered indented code (including in blockquotes and immediately after headings or a closed fence), an escaped comment opener, Unicode usernames, quoted and escaped multi-word usernames, prose that only resembles a local path, and a “Reply to Reviewers” heading.

**Checker:** Git blob `da1486e27044e9930ab4639f9e34a3f60506e808`; Python 3.12.14. The [machine-readable report](verify_manuscript.json) records the checker and corpus SHA-256 hashes, opaque artifact IDs, finding locations, and seed results without source excerpts or private paths.
