# 🚀 SCENARIO MVP Sprint (Week 1-4)

**Status:** 🟢 Week 1 - Foundation Phase  
**Last Updated:** 2026-12-08  
**Goal:** Build MVP with persistence + web UI + funding applications

---

## 📊 Sprint Overview

| Week | Focus | Deliverable | Status |
|------|-------|-------------|--------|
| **1** | Market research + foundation | 10 interviews booked, funding tracker, technical roadmap | 🟢 In Progress |
| **2** | Persistence + CLI | Working persistence layer, 8 CLI commands | ⏳ Upcoming |
| **3** | Web UI + FastAPI | Live web UI, 15 API endpoints | ⏳ Upcoming |
| **4** | Polish + funding | MVP deployed, grant applications submitted | ⏳ Upcoming |

---

## ✅ WEEK 1 CHECKLIST (This Week!)

### 🎙️ Market Research & Interviews

- [ ] **Day 1-2: Prepare interview materials**
  - [x] Create broad interview guide (docs/interview-guide-broad.md)
  - [ ] Create LinkedIn cold-outreach template
  - [ ] Setup Calendly for scheduling
  - [ ] Create interview record template

- [ ] **Day 2-3: Send interview requests**
  - [ ] Target: 50 LinkedIn messages → 15 confirmed → 10 actual interviews
  - [ ] Segments: 3-4 startups, 2-3 consulting, 2-3 public sector, 1-2 enterprise
  - [ ] Track in spreadsheet (name, segment, company, confirmed date)

- [ ] **Day 3-7: Conduct interviews**
  - [ ] Interview 1: Startup/product
  - [ ] Interview 2: Startup/product
  - [ ] Interview 3: Consulting firm
  - [ ] Interview 4: Consulting firm
  - [ ] Interview 5: Public sector
  - [ ] Interview 6: Public sector
  - [ ] Interview 7-10: Flexible (more of strongest segment)

- [ ] **Day 7: Synthesize findings**
  - [ ] Create 1-pager per segment
  - [ ] Identify pilot candidates
  - [ ] Publish summary in GitHub discussions

**Success Metric:** 8-10 interviews completed, 70%+ say "this solves a real problem"

---

### 💰 Funding & Grants Research

- [x] **Day 1-2: Create funding tracker** (docs/funding-tracker.md)
  - [x] EU Innovation Council listed
  - [x] Vinnova + Tillväxtverket listed
  - [x] VC funds identified (Atomico, Creandum, Lowercarbon)
  - [x] Angel networks listed (Swedish Founders, Susanero)

- [ ] **Day 3-4: Research + register**
  - [ ] Register for EU Innovation Council platform
  - [ ] Download Vinnova 2027 call documents (when published)
  - [ ] Identify 10-15 angel investors on LinkedIn
  - [ ] Join Swedish Founders community

- [ ] **Day 5: Draft pitch materials (draft only)**
  - [ ] Outline 7-slide pitch deck (don't build yet)
  - [ ] Outline one-pager (don't build yet)
  - [ ] Gather example data/logo

**Success Metric:** Funding tracker complete, platforms registered, warm intros identified

---

### 🛠️ Technical Foundation

- [x] **Day 1: Design & plan architecture**
  - [x] Create technical roadmap (docs/technical-roadmap.md)
  - [x] Define tech stack (SQLAlchemy, FastAPI, Svelte)
  - [x] Plan 4-week sprint phases

- [x] **Day 2-3: Implement persistence layer**
  - [x] Create SQLAlchemy models (ProjectModel, Scenario, Operation, AuditLog)
  - [x] Implement save/load/list operations
  - [x] Write 8 persistence tests
  - [x] Handle serialization/deserialization
  - [x] All tests pass ✅

- [ ] **Day 4-7: Prepare for Week 2**
  - [ ] Update README with new architecture
  - [ ] Create feature branch `feature/cli`
  - [ ] Write CLI specification (8 commands)
  - [ ] Prepare requirements.txt (already done ✅)

**Success Metric:** Persistence layer tested and committed, all 18 tests passing

---

## 📅 WEEK 2 CHECKLIST (Next Week)

### CLI Implementation
- [ ] Implement 8 commands (new, show, list, challenge, variable, trace, compare, history)
- [ ] Write CLI tests (4-5 test cases)
- [ ] Integration test: Create → Challenge → Compare workflow

### Documentation & Communications
- [ ] Publish interview findings in GitHub discussions
- [ ] Update README with quick start guide
- [ ] Create GETTING_STARTED.md

---

## 🎯 Daily Standup Template

```
Date: [DATE]
Phase: [WEEK X - PHASE NAME]

✅ Yesterday:
- [What was completed]

🔄 Today:
- [What you're working on]
- [Expected blockers]

⏭️ Tomorrow:
- [Next task]
```

---

## 📈 Success Metrics (End of Week 1)

| Metric | Target | Current | Status |
|--------|--------|---------|--------|
| **Interviews booked** | 10+ | 0 | ⏳ |
| **Funding research** | Complete | 🟢 Done | ✅ |
| **Technical design** | Complete | 🟢 Done | ✅ |
| **Persistence layer** | Implemented | 🟢 Done | ✅ |
| **Code tests** | 18 passing | 🟢 18 | ✅ |
| **Git commits** | 2-3 | 1 | 🟡 |

---

## 🔗 Key Artifacts

| Document | Status | Link |
|----------|--------|------|
| **Interview Guide (Broad)** | ✅ Done | docs/interview-guide-broad.md |
| **Funding Tracker** | ✅ Done | docs/funding-tracker.md |
| **Technical Roadmap** | ✅ Done | docs/technical-roadmap.md |
| **Persistence Layer** | ✅ Done | backend/src/scenario_core/persistence.py |
| **Persistence Tests** | ✅ Done | backend/tests/unit/test_persistence.py |
| **Pitch Deck** | ⏳ Week 4 | — |
| **One-pager** | ⏳ Week 4 | — |

---

## 🚨 Blockers & Decisions

### Current Blockers
None yet - sprint on track.

### Decisions Made
- ✅ Tech stack: SQLAlchemy + FastAPI + Svelte (decided Week 1)
- ✅ Database: SQLite for MVP, PostgreSQL for pilot (decided Week 1)
- ✅ Interview scope: Broaden to all AI/digitalization, not just public sector

### Decisions Needed
- [ ] After interviews: Which segment to focus on first?
- [ ] After interviews: Which pilot project to pursue?
- [ ] Week 3: Svelte or React for web UI? (Svelte chosen as default)

---

## 🎓 Learning Log

### Week 1 Discoveries
- **Persistence complexity**: Enum/dataclass serialization required careful handling
- **Market: Wider than expected**: Interest from startups, consulting, enterprise
- **Tech decision**: SQLAlchemy+SQLite is solid foundation for MVP

---

## 🔗 Related Issues & PRs

| Type | Reference | Status |
|------|-----------|--------|
| Commit | 222e19a | ✅ Merged |
| Discussion | — | 🔄 To create |
| Issue | — | 🔄 To create |

---

## 📞 Contact & Communications

**Weekly sync:** TBD (Björn decides timing)  
**Interview notes:** Confidential (not in public repo)  
**Public findings:** GitHub discussions + weekly updates

---

**Next Sprint Review:** End of Week 2 (target 2026-12-22)  
**Expected deliverables:** Working CLI + interview findings published
