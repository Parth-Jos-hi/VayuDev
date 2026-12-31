# Stage 0 — Project initialization

**Status / evidence:** Confirmed complete.

**Objective:** Create the repository, isolate configuration and establish reproducible local development.

### Work and requirements
- Initialize Git, Python virtual environment and dependency manifest; use FastAPI app factory or existing application entry point, health endpoint, project packages and environment template.
- Define backend, frontend, data, research and documentation boundaries; exclude secrets, virtualenv, generated caches and sensitive evidence from version control.
- Record Windows PowerShell setup and portable paths; use existing Python 3.14.6 environment if dependency compatibility is verified.

### Files and folders (reuse actual equivalents)
- `backend/app/main.py` — application and health route; verify existing implementation.
- `backend/pyproject.toml` — package/dependency and pytest configuration.
- `backend/.env.example`, `.gitignore`, `README.md` — configuration contract and local setup.
- `backend/tests/test_health.py` — health smoke test.

### Completion gate
Health endpoint works; fresh setup is reproducible; no secrets committed.

### Learning topics
Virtual environments, imports, HTTP, ASGI, environment variables, Git.
