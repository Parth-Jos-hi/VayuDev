# Repository layout and change policy

Known paths are interleaved with proposed paths below. A tree is a planning aid, not proof that the files exist. Inspect actual repository and reuse equivalent modules. Never create empty placeholders solely to match this tree.

```text
VayuDev/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/          # config, security, permissions, logging, policies
│   │   ├── db/
│   │   │   ├── session.py
│   │   │   └── models/    # venues.py; additional domain models when required
│   │   ├── schemas/       # ingestion and public contracts
│   │   ├── integrations/  # venue_dataset.py; provider/storage adapters
│   │   ├── services/      # venue_transformer, ingestion_service, loader; domain services
│   │   ├── jobs/          # discover_venues, verify_venues, reconcile_venues; later scheduled jobs
│   │   ├── api/routes/    # proposed router location; use actual existing layout
│   │   ├── agents/        # optional existing orchestration boundaries only
│   │   └── ml/            # Stage 12 if approved
│   ├── migrations/versions/
│   ├── tests/{unit,integration,api}/
│   ├── pyproject.toml
│   └── .env.example
├── data/processed/vayudev_master_facilities.csv
├── research/              # existing evidence, do not replace
├── frontend/              # framework decision pending verification
├── docs/
└── README.md
```

## Before editing
Use `git status --short`, `git ls-files`, `Get-ChildItem backend/app -Recurse -File`, `Get-Content backend/pyproject.toml` from root as appropriate. Inspect relevant schemas and tests, not secret-bearing `.env` contents. Confirm active branch and migration head. List change set grouped into edit/reuse/create. Keep tests in existing conventions; no speculative folders. Stage-specific file maps are in `stages/` and the master prompt.
