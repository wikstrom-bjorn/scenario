# Technical Roadmap & MVP Architecture

**Version:** 2.0 (MVP with persistence + web UI)  
**Status:** Sprint Planning (Week 1-4)  
**Last Updated:** 2026-12-08

---

## 🎯 MVP Scope (Weeks 1-4)

### Core Deliverables
```
✅ Persistence Layer (SQLite/PostgreSQL)
✅ FastAPI backend (10-15 endpoints)
✅ Web UI prototype (Svelte)
✅ CLI interface (8-10 commands)
✅ Pilot case study
✅ Deployment to Render.com
```

### Tech Stack Decision

| Component | Option | Rationale |
|-----------|--------|-----------|
| **Database** | SQLite (MVP) → PostgreSQL (pilot) | Simple local dev, scales to cloud |
| **Backend** | Python FastAPI | Modern, async, auto-docs (Swagger) |
| **Frontend** | Svelte + Vite | Lightweight, fast, TypeScript ready |
| **Styling** | TailwindCSS | Utility-first, rapid prototyping |
| **Graphs** | Visx (Visx) | React-based, good for dependency graphs |
| **Deployment** | Render.com | Free tier, auto-deploy from GitHub |
| **API Docs** | FastAPI built-in Swagger | Zero config |

---

## 📊 Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│                    SCENARIO MVP ARCHITECTURE             │
└─────────────────────────────────────────────────────────┘

┌─────────────────────┐
│   Web Frontend      │
│  (Svelte + React)   │
│                     │
│ Pages:              │
│ • Projects list     │
│ • Project detail    │
│ • Scenario branches │
│ • Challenge flow    │
│ • Comparison        │
└──────────┬──────────┘
           │ HTTP REST API
           ↓
┌──────────────────────────────┐
│   FastAPI Backend            │
│                              │
│ Endpoints:                   │
│ POST   /projects             │
│ GET    /projects/{id}        │
│ POST   /scenarios            │
│ POST   /scenarios/{id}/trace │
│ GET    /compare              │
│ ...                          │
└──────────┬───────────────────┘
           │ SQLAlchemy ORM
           ↓
┌──────────────────────────────┐
│   Database                   │
│  (SQLite or PostgreSQL)      │
│                              │
│ Tables:                      │
│ • project_models             │
│ • scenarios                  │
│ • operations                 │
│ • audit_log                  │
└──────────────────────────────┘

┌──────────────────────────────┐
│   Core Analytical Engine     │
│  (scenario_core/)            │
│                              │
│ • models.py (domain objects) │
│ • operations.py (algorithms) │
│ • persistence.py (save/load) │
└──────────────────────────────┘

┌──────────────────────────────┐
│   CLI Interface              │
│  (scenario/cli.py)           │
│                              │
│ Commands:                    │
│ • scenario new               │
│ • scenario challenge         │
│ • scenario compare           │
│ ...                          │
└──────────────────────────────┘
```

---

## 📁 Directory Structure (Post-MVP)

```
scenario/
├── backend/
│   ├── src/
│   │   └── scenario_core/
│   │       ├── __init__.py              ✅ (exists)
│   │       ├── models.py                ✅ (exists)
│   │       ├── operations.py            ✅ (exists)
│   │       ├── persistence.py           🔄 (NEW — Week 2)
│   │       ├── cli.py                   🔄 (NEW — Week 2)
│   │       └── api.py                   🔄 (NEW — Week 3)
│   ├── tests/
│   │   ├── unit/
│   │   │   ├── test_models.py           ✅ (exists)
│   │   │   ├── test_reassessment.py     ✅ (exists)
│   │   │   └── test_persistence.py      🔄 (NEW — Week 2)
│   │   └── acceptance/
│   │       ├── test_core_counterfactual.py  ✅ (exists)
│   │       └── test_e2e_workflow.py     🔄 (NEW — Week 4)
│   ├── requirements.txt                 🔄 (NEW)
│   └── pyproject.toml                   ✅ (update)
│
├── frontend/
│   ├── src/
│   │   ├── App.svelte                   🔄 (NEW)
│   │   ├── pages/
│   │   │   ├── Projects.svelte          🔄 (NEW)
│   │   │   ├── ProjectDetail.svelte     🔄 (NEW)
│   │   │   ├── Scenarios.svelte         🔄 (NEW)
│   │   │   ├── Challenge.svelte         🔄 (NEW)
│   │   │   └── Compare.svelte           🔄 (NEW)
│   │   ├── components/
│   │   │   ├── DependencyGraph.svelte   🔄 (NEW)
│   │   │   ├── ImpactTrace.svelte       🔄 (NEW)
│   │   │   └── ...
│   │   └── lib/
│   │       └── api.ts                   🔄 (NEW)
│   ├── vite.config.js                   🔄 (NEW)
│   ├── package.json                     🔄 (NEW)
│   └── tailwind.config.js               🔄 (NEW)
│
├── examples/
│   ├── ai_oversight.py                  ✅ (exists)
│   ├── edtech_recommender.py            🔄 (NEW)
│   └── digital_transform.py             🔄 (NEW)
│
├── docs/
│   ├── project-description.md           ✅ (exists)
│   ├── technical-architecture.md        ✅ (exists)
│   ├── interview-guide-broad.md         ✅ (NEW)
│   ├── funding-tracker.md               ✅ (NEW)
│   ├── technical-roadmap.md             ✅ (THIS FILE)
│   ├── MVP-SPECIFICATION.md             🔄 (NEW)
│   ├── API-REFERENCE.md                 🔄 (NEW)
│   ├── DEPLOYMENT.md                    🔄 (NEW)
│   └── GETTING_STARTED.md               🔄 (NEW)
│
├── Dockerfile                           🔄 (NEW)
├── docker-compose.yml                   🔄 (NEW)
├── .github/workflows/
│   ├── tests.yml                        🔄 (NEW)
│   └── deploy.yml                       🔄 (NEW)
│
├── README.md                            ✅ (update)
├── LICENSE                              ✅ (exists)
├── .gitignore                           ✅ (update)
└── pyproject.toml                       ✅ (update)
```

---

## 🔄 Sprint Schedule (4 Weeks)

### **WEEK 1: Foundation**
- [ ] Market research interviews (6-9 calls)
- [ ] Funding research + tracker setup
- [ ] Design technical roadmap (this doc)
- [ ] Create git branch: `feature/persistence`
- **Deliverable:** 10 booked interviews + technical plan

### **WEEK 2: Persistence + CLI**
- [ ] Implement SQLAlchemy models + save/load
- [ ] Implement CLI with 8 commands
- [ ] Write persistence tests (4 test cases)
- [ ] Publish interview findings (GitHub discussion)
- **Deliverable:** Working persistence + CLI, all tests pass

### **WEEK 3: Web UI + FastAPI**
- [ ] Setup Svelte + Vite project
- [ ] Build 7 core UI pages
- [ ] Implement FastAPI backend (15 endpoints)
- [ ] Create pilot case study (EdTech or other)
- **Deliverable:** Live web UI + working end-to-end workflow

### **WEEK 4: Polish + Launch**
- [ ] E2E integration tests
- [ ] Write comprehensive documentation
- [ ] Deploy to Render.com
- [ ] Create pitch deck + one-pager
- [ ] Submit grant applications
- **Deliverable:** MVP live + funding applications submitted

---

## 🛠️ Implementation Details

### Persistence Layer (Week 2)

**File:** `backend/src/scenario_core/persistence.py`

**Components:**
```python
class ScenarioRepository:
    # SQLAlchemy models
    # - ProjectModel table (save/load ProjectModelState)
    # - Scenario table (save/load ScenarioState)
    # - Operation table (operation history)
    # - AuditLog table (who did what when)
    
    # Methods
    def save_project_model(state: ProjectModelState) -> str
    def load_project_model(project_id: str) -> ProjectModelState
    def list_scenarios(project_id: str) -> list[ScenarioState]
    def save_scenario(state: ScenarioState) -> str
    def load_scenario(scenario_id: str) -> ScenarioState
    def replay_operations(scenario_id: str) -> ScenarioState
```

**Tests:**
- `test_save_and_load_project_model`
- `test_save_and_load_scenario`
- `test_replay_operations_reproduces_state`
- `test_concurrent_save_handles_versions`

---

### CLI Interface (Week 2)

**File:** `backend/src/scenario_core/cli.py`

**Commands (8-10):**
```
scenario new --name "My Project" --description "..."
scenario show <project_id>
scenario list-projects
scenario assume <project_id> --id "assumption_1" --statement "..."
scenario variable <project_id> --name "var_1" --value "value"
scenario branch <project_id> --title "Alternative scenario"
scenario challenge <scenario_id> --assumption "assumption_1" --new-status "challenged"
scenario trace <scenario_id> --source "variable_1"
scenario compare <baseline_id> <alternative_id>
scenario history <scenario_id>
```

---

### FastAPI Backend (Week 3)

**File:** `backend/src/scenario_core/api.py`

**Endpoints (15-20):**
```
POST   /projects
GET    /projects
GET    /projects/{project_id}
PUT    /projects/{project_id}

POST   /projects/{project_id}/scenarios
GET    /projects/{project_id}/scenarios
GET    /scenarios/{scenario_id}

POST   /scenarios/{scenario_id}/challenge
POST   /scenarios/{scenario_id}/modify-variable
GET    /scenarios/{scenario_id}/trace

POST   /compare
GET    /compare/results

GET    /docs              (Swagger UI)
GET    /health            (Health check)
```

---

### Web UI Pages (Week 3)

**File:** `frontend/src/pages/`

| Page | Purpose | Components |
|------|---------|-----------|
| **Projects** | List all projects | ProjectCard, NewProjectForm |
| **ProjectDetail** | View model | AssumptionTable, VariableTable, DependencyGraph |
| **Scenarios** | List scenario branches | ScenarioCard, BranchTree |
| **Challenge** | Modify assumption | ChallengeForm, ImpactTrace |
| **Compare** | Side-by-side view | ScenarioDiff, ChangeLog |

---

## 📦 Dependencies

**Python (backend):**
```
fastapi>=0.100
sqlalchemy>=2.0
pydantic>=2.0
click>=8.0
pytest>=7.0
```

**JavaScript (frontend):**
```
svelte: ^4.0
vite: ^5.0
tailwindcss: ^3.0
@visx/visx: ^3.0
axios: ^1.0
```

---

## 🚀 Deployment

### Local Development
```bash
# Backend
cd backend
pip install -r requirements.txt
uvicorn src.scenario_core.api:app --reload

# Frontend
cd frontend
npm install
npm run dev
```

### Production (Render.com)
1. Push to GitHub
2. Connect Render.com to repo
3. Deploy backend (Python service)
4. Deploy frontend (Static site)
5. Configure environment variables (DATABASE_URL, etc.)

**Estimated cost:** €0-7/month (free tier + paid PostgreSQL)

---

## ✅ Definition of Done (MVP Complete)

- [ ] All 9 existing tests pass
- [ ] 4+ new persistence tests pass
- [ ] CLI works end-to-end (create → challenge → compare)
- [ ] Web UI loads all 7 pages
- [ ] API endpoints return correct responses
- [ ] Database persists state across sessions
- [ ] E2E workflow test passes (create → branch → modify → trace → compare)
- [ ] Deployment works on Render.com
- [ ] README updated with quick start
- [ ] API documentation (Swagger) is accurate
- [ ] 1 pilot case study fully modeled
- [ ] No critical bugs in GitHub issues

---

## 🎯 Success Metrics (End of Week 4)

| Metric | Target | Measure |
|--------|--------|---------|
| **Code coverage** | 70%+ | pytest coverage report |
| **API response time** | <100ms | Average for 10 requests |
| **Database queries** | <50ms | Trace save/load operations |
| **UI load time** | <2s | First contentful paint |
| **Interview signal** | 70%+ say YES to need | Count of positive responses |
| **Pilot candidates** | 1-2 confirmed | Email + calendar confirmation |
| **Deployment** | Live URL working | curl https://scenario-mvp.onrender.com/health |
| **Git commits** | 30-40 | Weekly commit log |

---

## 🔮 Post-MVP Roadmap (Months 2-6)

### Month 2: Hardening
- [ ] Error handling & validation
- [ ] Rate limiting + auth (simple)
- [ ] Data migration tools
- [ ] Backup/restore

### Month 3: AI Integration
- [ ] LLM-assisted dependency suggestion
- [ ] Impact scoring (simple ML)
- [ ] Natural language query support

### Month 4: Scaling
- [ ] Multi-user projects (access control)
- [ ] Real-time collaboration
- [ ] Advanced search + filtering
- [ ] Data export (PDF, CSV)

### Month 5-6: Product
- [ ] Customer feedback loop
- [ ] Advanced reporting
- [ ] Integration with third-party tools
- [ ] Pricing + billing (if applicable)

---

**Last Updated:** 2026-12-08  
**Next Review:** End of Week 1 (after interviews + market validation)
