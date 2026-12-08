# Rust vs Python for Scenario MVP — Decision Analysis

**Date:** 2026-12-08  
**Context:** 4-week MVP sprint, 1 FTE, market validation focus  
**Question:** Would Rust be better than Python?

---

## TL;DR

**NO. Python is the right choice for Scenario MVP.**

Rust would add 3-6 months of development time, eliminate your funding runway, and delay market validation by half a year. You'd solve engineering problems that don't exist yet.

**Choose Rust later** (if ever) only if you hit specific technical constraints that Python can't solve: extreme scale, deterministic timing, embedded systems, or ultra-low latency.

---

## Comparison Matrix

| Dimension | Python | Rust | Winner for MVP |
|-----------|--------|------|-----------------|
| **Time to MVP** | 4-6 weeks | 12-20 weeks | 🟢 Python (4-5x faster) |
| **Learning curve** | Known | Steep borrow checker | 🟢 Python |
| **Market validation** | Now | 6+ months away | 🟢 Python |
| **Funding runway** | 12 months | 6 months | 🟢 Python |
| **Team hiring** | Easy | Very hard | 🟢 Python |
| **Performance** | Good enough | Perfect | 🟡 Python (sufficient for MVP) |
| **Deployment** | Simple | Simple | 🟩 Tie |
| **Database ORM** | Mature (SQLAlchemy) | Immature (sqlx) | 🟢 Python |
| **Web framework** | Mature (FastAPI) | Mature (Axum) | 🟩 Tie |
| **Type safety** | Weak | Strong | 🟢 Rust (but overkill now) |
| **Persistence needs** | Straightforward | Same complexity | 🟩 Tie |

**Score: Python 7-2 against Rust for this stage**

---

## Detailed Analysis

### 1. Time-to-Market Impact

**Python path (this sprint):**
```
Week 1: Foundation (interviews, research)
Week 2: Persistence + CLI (40h of coding)
Week 3: Web UI + FastAPI (50h of coding)
Week 4: Polish + deploy (30h of coding)

Total: ~120h coding, 4-6 weeks to market
Result: MVP deployed, 1 pilot running by Jan 2027
```

**Rust path (hypothetical):**
```
Week 1-2: Learn Rust + ecosystem (60h minimum)
Week 3-4: Persistence layer (80h, borrow checker friction)
Week 5-7: Web framework + serialization (100h+)
Week 8-9: Deployment + polish (40h)

Total: ~280-300h coding, 12-20 weeks to market
Result: Same MVP, but Jan 2028 instead of Jan 2027
Opportunity cost: 12 months of market learning lost
```

**Verdict:** Python gets you to market **8-14x faster** at this stage.

---

### 2. Rust Complexity You Don't Need Yet

Rust's selling points for Scenario would be:

| Feature | Why Rust Shines | Why You Don't Need It Now |
|---------|-----------------|--------------------------|
| **Memory safety** | Zero undefined behavior | Python GC is fine for MVP |
| **Concurrency** | Fearless concurrency (mutexes) | FastAPI async handles concurrency |
| **Performance** | <1ms latency, zero allocation | Graph tracing is <100ms, acceptable |
| **Type system** | Compile-time guarantees | Pydantic gives runtime validation |
| **Embedded/WASM** | Native compilation | You're not deploying to IoT |

**What you *actually* need:**
- ✅ Correct analytical logic (Python handles)
- ✅ Reasonable performance (<100ms per operation)
- ✅ Reliable persistence (SQLAlchemy does this)
- ✅ Fast iteration with market feedback (Python enables)

**Rust's strengths are answers to problems you don't have yet.**

---

### 3. Funding & Hiring Reality

**Python MVP:**
- Hire Python dev: 100 applicants, €40-60k/year
- Onboard: 2-3 weeks
- Productive: Week 4

**Rust MVP:**
- Hire Rust dev: 5-10 qualified applicants, €60-80k/year
- Onboard: 4-6 weeks (teaching Rust philosophy)
- Productive: Week 8+

**Funding impact:**
- Python MVP: €150k seed for 12 months (1 eng + customer dev)
- Rust MVP: €200k+ seed for 12 months (more engineering)
- **But** Rust path only gets you to MVP in month 5, leaving 7 months runway

**You'd run out of money before hitting product-market fit.**

---

### 4. Specific Rust Pain Points for Your Use Case

#### 4a. Dataclass/Enum Serialization
You just fixed complex JSON serialization in Python (Assumption, Dependency, RiskAssessment with Enums).

**In Rust:**
```rust
// Requires serde, careful derive macros, custom serialization
#[derive(Serialize, Deserialize)]
struct Assumption {
    id: String,
    statement: String,
    #[serde(rename = "status")]
    status: AssumptionStatus,  // Must impl serde
}

// Nested tuples with enums? Even more complex
// You'd spend 20-40 hours getting serialization right
```

**In Python:**
```python
# You already did this in persistence.py
# 15 lines of custom serialization handled both Enums and dataclasses
# Done in 2 hours
```

**Verdict:** Python won here.

#### 4b. ORM & Database Schema
You're using SQLAlchemy (industry standard, 20+ years mature).

**Rust alternatives:**
- `sqlx`: Query macro-based, compile-time checking (great but)
- `diesel`: Powerful but heavy boilerplate
- `sea-orm`: Newer, less battle-tested
- `tokio-postgres`: Low-level, requires manual query writing

**SQLAlchemy advantages:**
- Automatic schema generation (`Base.metadata.create_all()`)
- Relationship handling
- Migration tools (Alembic)
- 10,000+ Stack Overflow questions answered

**Verdict:** Python's ORM ecosystem is 5+ years ahead of Rust for this use case.

#### 4c. The Borrow Checker Learning Curve

For Scenario's scenario-tracing algorithm (following dependency graphs):

**Python:**
```python
def trace_impact(source_id: str, dependencies: list[Dependency]) -> list[ImpactPath]:
    # Straightforward recursive/iterative traversal
    # No lifetime annotations needed
    # Quick to write, easy to refactor
```

**Rust:**
```rust
fn trace_impact<'a>(
    source_id: &str,
    dependencies: &'a [Dependency],
    visited: &mut HashSet<&'a str>,
) -> Result<Vec<ImpactPath<'a>>, TraceError> {
    // Lifetime annotations for every reference
    // Borrow checker enforces correctness (good!)
    // But adds 50% more code
    // Refactoring is painful
}
```

You'd spend hours fighting the borrow checker, learning Rust idioms.

**Verdict:** Python lets you iterate faster.

---

## When Rust WOULD Make Sense

If Scenario hits ANY of these constraints, reconsider Rust:

### Scenario A: Scale Crisis
```
You have 1000 customers with projects containing 10,000+ dependencies.
Tracing impacts takes 10 seconds instead of 100ms.
API latency kills adoption.
```
→ **Rewrite persistence + trace engine in Rust**

### Scenario B: Embedded/Edge Deployment
```
Customers want to run Scenario locally on-device (no cloud).
Memory footprint matters (embedded, mobile).
Need native binaries, not Docker.
```
→ **Rewrite in Rust + WASM**

### Scenario C: Mission-Critical Determinism
```
Financial institutions want absolute proof that every trace is correct.
They need compile-time verification of safety properties.
They won't accept "Python GC might pause threads."
```
→ **Rewrite in Rust for formal guarantees**

### Scenario D: Real-Time AI Model Serving
```
You integrate LLMs for auto-scoring impacts.
Inference latency <10ms is critical.
You need concurrent model serving, zero-copy buffers.
```
→ **Rewrite inference layer in Rust**

**Current status: NONE of these apply.**

---

## Hybrid Approach (If You Were Torn)

If you *really* wanted Rust benefits without full rewrite:

```
Week 1-4: Python MVP (FastAPI + SQLAlchemy)
Week 5-8: Identify bottleneck (probably it's your business logic, not Rust)
Week 9-12: IF performance is issue, rewrite just that module in Rust
           Expose via PyO3 to Python code
           
Result: Best of both worlds, but only if needed
```

**Reality check:** You probably won't need this. The bottleneck will be:
- Database queries (fix with indexes, not Rust)
- UI rendering (fix with frontend, not Rust)
- API design (fix with caching, not Rust)

---

## The Real Question

**"Should I build Scenario in Rust?"**

Reframe: **"Can I afford to be 3-4x slower to market for type safety I don't yet need?"**

Your actual constraints:
- ✅ You have 1 person
- ✅ You need to validate market in 3-4 months
- ✅ You need to raise funding while proving traction
- ✅ You need to hire, not teach Rust ecosystem

**Python let's you do all four. Rust doesn't.**

---

## Decision Framework

Use this checklist to revisit this decision:

**Switch to Rust if:**
- [ ] You've shipped Python MVP and hit a hard performance wall
- [ ] You can't optimize further with Python (profiled and confirmed)
- [ ] You have 2-3 Rust engineers available (not 1 FTE in Python)
- [ ] Market validation proves enough customer value to justify rewrite
- [ ] You have funding for 6+ month rewrite cycle

**Stay with Python if:** (All true for you now)
- [x] First MVP < 3 months
- [x] Market validation is unknown
- [x] 1 person team
- [x] Need to hire developers later
- [x] Faster iteration matters more than type safety

---

## My Recommendation

**Use Python for MVP + Pilot phase (now → Q2 2027).**

**Revisit Rust decision after:**
1. You ship MVP and deploy to 2-3 pilot customers
2. You gather real performance metrics
3. You identify actual bottlenecks (likely not performance)
4. You raise seed funding and hire more engineers
5. You have product-market fit signal

At that point, **if** performance is a constraint, you can:
- Rewrite the trace engine in Rust (100-200h)
- Keep web API in Python (FastAPI can call Rust)
- Get 10x performance where it matters

**But I'm 90% confident you won't need to.** The constraints will be:
- Business logic clarity (Python is better)
- Feature velocity (Python is better)
- Hiring (Python is better)

---

## Final Verdict

| Scenario | Recommendation | Confidence |
|----------|-----------------|------------|
| **MVP (now)** | Python | 🟢 95% |
| **Pilot (Q1-Q2 2027)** | Python | 🟢 85% |
| **Scale (Q3+ 2027)** | Python + selective Rust | 🟡 65% |
| **Year 2+ (if successful)** | Rust for performance | 🟡 50% (depends on market) |

**Start with Python. You can always rewrite later.** (And often won't need to.)

---

**Cost of Being Wrong:**

- **Wrong choice (Rust now):** 8 months lost, funding runway gone, market opportunity missed
- **Wrong choice (Python forever):** Performance issues fixable, can rewrite specific modules

**Asymmetric risk:** Python is the safer bet.

---

**Last Updated:** 2026-12-08  
**Review Date:** After MVP shipped (target Q1 2027)
