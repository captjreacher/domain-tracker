# Archive Plan

This document tracks legacy or duplicate code scheduled for archival as part of consolidating on services/node-backend and migrating storage to Neon/Prisma/JWT.

Planned archive (pending verification):

- Python (legacy/demo)
  - email_sender.py – demo/cron-like script not integrated with the GUI
  - registrars/utils.py – unused helper (availability handled elsewhere)
- Node/TypeScript (duplicate API implementations)
  - src/ – separate Fastify API tree; consolidate on services/node-backend
  - node/config/ – standalone config package; superseded by backend configUtils
- Docs/marketing
  - INVESTOR_PACK.md, About dotcomseekr.md → move to docs/archive/ if kept
- CI
  - Prefer ci.yml and remove duplication with node-backend.yml once the consolidation is complete

Notes:
- Initial step adds repository abstraction and Neon client placeholder without behavior change.
- After verifying parity in services/node-backend tests, we will remove the deprecated trees and update CI.
