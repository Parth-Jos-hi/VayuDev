# Roadmap

Stage 0–14 inclusive = 15 numbered stages. Exact original full roadmap unavailable; this is a reconstructed roadmap. Read each stage file for detailed tasks, folders, dependencies, learning and completion criteria.

| Stage | Name | Status | Work plan |
|---|---|---|---|
| 0 | Project initialization | Confirmed complete | [Stage 0](stages/stage-00.md) |
| 1 | Database foundation | Confirmed complete | [Stage 1](stages/stage-01.md) |
| 2 | Authentication and authorization | Confirmed complete | [Stage 2](stages/stage-02.md) |
| 3 | Venue data ingestion | Confirmed complete by user | [Stage 3](stages/stage-03.md) |
| 4 | Venue management and discovery API | Reconstructed; next in current baseline | [Stage 4](stages/stage-04.md) |
| 5 | Geospatial engine | Stage name supported by prior discussions | [Stage 5](stages/stage-05.md) |
| 6 | Scoring and recommendation engine | Stage name supported by prior discussions | [Stage 6](stages/stage-06.md) |
| 7 | Routing agent | Prior branch discussed implementation; provider reliability remains unresolved | [Stage 7](stages/stage-07.md) |
| 8 | Air quality agent and data pipeline | Planned in prior discussions; extensive research filenames available | [Stage 8](stages/stage-08.md) |
| 9 | Owner management | Explicitly confirmed by user | [Stage 9](stages/stage-09.md) |
| 10 | Community reviews and verification | Reconstructed from research themes | [Stage 10](stages/stage-10.md) |
| 11 | Trust and administration system | Reconstructed from research themes | [Stage 11](stages/stage-11.md) |
| 12 | Air quality forecasting and ML | Reconstructed from prior forecasting research | [Stage 12](stages/stage-12.md) |
| 13 | Frontend development | Reconstructed; frontend stack not confirmed | [Stage 13](stages/stage-13.md) |
| 14 | Production deployment and final testing | Reconstructed; hosting choices not confirmed | [Stage 14](stages/stage-14.md) |

## Dependencies
0 → 1 → 2 → 3 → 4 → 5 → 6; Stage 7 routes enrich ranking, Stage 8 air quality can proceed even if routing provider not reliable. Stage 9 owner management depends on authorization and catalog; 10 reviews/evidence builds on shared storage and venue models; 11 trust/moderation integrates 9/10; 12 depends on validated Stage 8 time series; 13 consumes stable API contracts; 14 integrates and validates all enabled functionality. Development can overlap only after scope agreement; do not mark optional feature released without its gate.
