# Implementation Plan: [FEATURE]

**Branch**: `[###-feature-name]` | **Date**: [DATE] | **Spec**: [link]
**Input**: Feature specification from `/specs/[###-feature-name]/spec.md`

**Note**: This template is filled in by the `/sp.plan` command. See `.specify/templates/commands/plan.md` for the execution workflow.

## Summary

[Extract from feature spec: primary requirement + technical approach from research]

## Technical Context

<!--
  ACTION REQUIRED: Replace the content in this section with the technical details
  for the project. The structure here is presented in advisory capacity to guide
  the iteration process.
-->

**Language/Version**: [e.g., Python 3.11, Swift 5.9, Rust 1.75 or NEEDS CLARIFICATION]  
**Primary Dependencies**: [e.g., FastAPI, UIKit, LLVM or NEEDS CLARIFICATION]  
**Storage**: [if applicable, e.g., PostgreSQL, CoreData, files or N/A]  
**Testing**: [e.g., pytest, XCTest, cargo test or NEEDS CLARIFICATION]  
**Target Platform**: [e.g., Linux server, iOS 15+, WASM or NEEDS CLARIFICATION]
**Project Type**: [single/web/mobile - determines source structure]  
**Performance Goals**: [domain-specific, e.g., 1000 req/s, 10k lines/sec, 60 fps or NEEDS CLARIFICATION]  
**Constraints**: [domain-specific, e.g., <200ms p95, <100MB memory, offline-capable or NEEDS CLARIFICATION]  
**Scale/Scope**: [domain-specific, e.g., 10k users, 1M LOC, 50 screens or NEEDS CLARIFICATION]

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

[Gates determined based on constitution file]

### Phase IV Infrastructure Gates (if applicable)

If this is a Phase IV infrastructure feature, verify:

- [ ] **Phase III Code Immutability (XI)**: Plan does NOT modify any Phase II/III application code
- [ ] **Infrastructure-Only Scope (XII)**: Plan ONLY includes Docker, Kubernetes, Helm artifacts
- [ ] **Reproducible Deployment (XIII)**: All versions pinned, no `latest` tags, declarative manifests
- [ ] **Minikube Compatibility (XIV)**: Resources sized for local dev, no cloud-specific services
- [ ] **AI-Assisted DevOps (XV)**: Plan uses kubectl-ai, kagent, or Claude Code for generation
- [ ] **Container Statelessness (XVI)**: No persistent data in container filesystems
- [ ] **Configuration Externalized (XVII)**: All config via ConfigMaps/Secrets, no hardcoded values
- [ ] **Secrets Management (XVIII)**: No secrets in version control, documented in .env.example
- [ ] **AI-First YAML (XIX)**: Manual YAML justified with explanation of AI tool failure

**REJECT** any Phase IV plan that modifies `backend/src/` or `frontend/src/` application code.

### Phase V Cloud-Native Gates (if applicable)

If this is a Phase V cloud-native feature, verify:

- [ ] **Event-Driven Architecture (XX)**: Plan uses events for communication, not synchronous calls
- [ ] **Service Decoupling (XXI)**: No tight coupling, no shared databases, no direct HTTP calls
- [ ] **Dapr-Only Infrastructure (XXII)**: All infrastructure via Dapr APIs, no direct SDKs
- [ ] **Kafka via Dapr Pub/Sub Only (XXIII)**: No direct Kafka clients, only Dapr Pub/Sub
- [ ] **Asynchronous Advanced Features (XXIV)**: Advanced features return 202 Accepted, process async
- [ ] **Independent Service Scalability (XXV)**: Each service independently scalable via HPA
- [ ] **Environment Portability (XXVI)**: Same code runs local (Minikube) and cloud with zero changes
- [ ] **Redpanda Cloud Default (XXVII)**: Redpanda Cloud for production, Docker for local
- [ ] **Helm-Only Deployment (XXVIII)**: All deployments via Helm, no raw kubectl apply
- [ ] **Constitution Compliance (XXIX)**: All principles validated, deviations justified

**REJECT** any Phase V plan that:
- Uses direct Kafka SDK instead of Dapr Pub/Sub
- Creates tight coupling between services
- Hardcodes secrets
- Uses synchronous operations for advanced features
- Bypasses Dapr for infrastructure access
- Uses raw `kubectl apply` instead of Helm

## Project Structure

### Documentation (this feature)

```text
specs/[###-feature]/
├── plan.md              # This file (/sp.plan command output)
├── research.md          # Phase 0 output (/sp.plan command)
├── data-model.md        # Phase 1 output (/sp.plan command)
├── quickstart.md        # Phase 1 output (/sp.plan command)
├── contracts/           # Phase 1 output (/sp.plan command)
└── tasks.md             # Phase 2 output (/sp.tasks command - NOT created by /sp.plan)
```

### Source Code (repository root)
<!--
  ACTION REQUIRED: Replace the placeholder tree below with the concrete layout
  for this feature. Delete unused options and expand the chosen structure with
  real paths (e.g., apps/admin, packages/something). The delivered plan must
  not include Option labels.
-->

```text
# [REMOVE IF UNUSED] Option 1: Single project (DEFAULT)
src/
├── models/
├── services/
├── cli/
└── lib/

tests/
├── contract/
├── integration/
└── unit/

# [REMOVE IF UNUSED] Option 2: Web application (when "frontend" + "backend" detected)
backend/
├── src/
│   ├── models/
│   ├── services/
│   └── api/
└── tests/

frontend/
├── src/
│   ├── components/
│   ├── pages/
│   └── services/
└── tests/

# [REMOVE IF UNUSED] Option 3: Mobile + API (when "iOS/Android" detected)
api/
└── [same as backend above]

ios/ or android/
└── [platform-specific structure: feature modules, UI flows, platform tests]
```

**Structure Decision**: [Document the selected structure and reference the real
directories captured above]

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| [e.g., 4th project] | [current need] | [why 3 projects insufficient] |
| [e.g., Repository pattern] | [specific problem] | [why direct DB access insufficient] |
