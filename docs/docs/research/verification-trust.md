# Verification, community evidence and trust

Prior research filenames E1–E5 and F4 indicate GPS verification, review security, photo verification, coordinated-review detection, community trust and synthetic evidence experiments. Results and calibrated thresholds are unavailable here. Recover summaries and policy rationale; do not assume synthetic tests prove production fraud detection.

## Research-to-policy mapping
| Area | Questions to resolve | Implementation gate |
|---|---|---|
| GPS (E1) | Distance threshold, accuracy, time, false positives/negatives | Consent, server calculation, replay prevention, minimize exact GPS retention |
| Review security (E2) | Duplicate/edit policy, auth, tampering, role conflict | Authorization and input tests |
| Photo evidence (E3) | What photo proves, metadata reliability, spoofing | Private media, moderation, no indoor air certainty from image |
| Coordination (E4) | Timing, shared patterns, benign group visits, false positives | Flag for review, no automatic accusations |
| Trust (E5) | Evidence weights, decay, cold start and calibration | Versioned policy, uncertainty and explainability |
| Evidence (F4) | Independence, expiry, contradictory signals | Audit history, review/revocation, material-change reverification |

Owner evidence vs community evidence vs independent verification must be stored and presented distinctly. Admin decision should include reason, reviewer, time and policy version; preserve appeal path and access logs. Evaluate harms of false positives and exclusion; no sensitive attribute scoring. Avoid treating GPS, photos or ratings as guarantees of indoor air quality.
