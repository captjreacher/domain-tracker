# DotcomSeekr Scaling Roadmap

## Product Context
DotcomSeekr is a Python desktop app built with CustomTkinter that checks domain availability, offering configurable TLDs, registrar APIs, and settings persistence via a `config.json` file.

---

## Scaling Roadmap & Technology Guidance

### Phase 0 – Foundation (Current State)
- **Inventory & Cleanup**
  - Audit codebase; remove debugging prints, document functions, and adopt a logging framework.
- **Local Packaging**
  - Use `pyinstaller`/`briefcase` to produce Windows/macOS executables.

### Phase 1 – Harden the Desktop App (0‑3 months)
- **Automated Testing & CI**
  - Expand existing test files, add GitHub Actions for linting and unit tests.
- **Modularization**
  - Break `backend_logic.py` into focused modules; introduce dependency injection for registrar integrations.
- **Settings Management**
  - Encrypt API keys in `config.json`; provide a migration utility for older configs.

### Phase 2 – Service-Oriented Core (3‑6 months)
- **Headless Backend**
  - Extract domain-checking logic into a FastAPI service with REST endpoints.
- **Concurrent Workloads**
  - Introduce task queue (Celery/RQ) for asynchronous domain checks; enable batch processing.
- **Persistence Layer**
  - Store search results and user preferences in a relational database (PostgreSQL/SQLAlchemy).

### Phase 3 – Web & Mobile Access (6‑12 months)
- **Web Front End**
  - Build React or Vue interface consuming the FastAPI service.
- **Authentication & Accounts**
  - Add OAuth/social login; provide user dashboards and saved searches.
- **Monitoring**
  - Implement Prometheus/Grafana dashboards and centralized logging (ELK/Opensearch).

### Phase 4 – Cloud-Scale Architecture (12‑18 months)
- **Containerization**
  - Package services in Docker; deploy with Kubernetes/ECS for horizontal scaling.
- **Registrar Plugins**
  - Define interface for multiple registrar APIs; add runtime plugin loading.
- **Rate-Limit & Cache**
  - Introduce request throttling and Redis caching to mitigate API limits.

### Phase 5 – Ecosystem & Intelligence (18+ months)
- **Marketplace & Integrations**
  - Offer a plugin marketplace for registrars, analytics, and marketing tools.
- **AI-Assisted Suggestions**
  - Provide machine-learning–driven name suggestions using historical availability data.
- **Enterprise Features**
  - Implement SLA-backed API tier, SSO, audit logs, and usage-based billing.

## Testing
- ⚠️ No tests were executed (planning-only activity).
