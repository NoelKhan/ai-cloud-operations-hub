# Architecture Decision Records (ADRs)

> Senior engineers don't just make decisions—they document them. ADRs show your thinking process.

---

## What is an ADR?

**ADR** = Architecture Decision Record

A short document that captures:
- **What** decision was made
- **Why** we made it (trade-offs considered)
- **When** it was made
- **Consequences** (good and bad)

**Why ADRs matter for your career:**
- Shows senior thinking
- Explains trade-offs you considered
- Proves you thought deeply
- Makes future decisions easier

---

## ADR Template

```markdown
# ADR-NNNN: [Brief title]

## Status
Proposed | Accepted | Deprecated | Superseded by ADR-NNNN

## Context
Why did we need to make this decision?

## Decision
What we decided to do.

## Rationale
Why we chose this option over alternatives.

## Consequences
What happens as a result (positive and negative)?

## Alternatives Considered
What else could we have done?
- Option A: ... (why not)
- Option B: ... (why not)

## Related Decisions
Links to other ADRs affected by this.

---
*Decided by: [Your name] on [Date]*
*Week: [X]*
```

---

## ADR-001: Use React for Frontend

```markdown
# ADR-001: Use React for Frontend

## Status
✅ Accepted

## Context
We needed a frontend framework for the Cloud Operations Dashboard.
Options: React, Vue, Svelte, Angular.

## Decision
Use **React + TypeScript** for the frontend.

## Rationale

### Why React?
1. **Market demand** (95% of job postings mention React)
   - Shows up on senior resumes
   - Interviewers know React
   
2. **Ecosystem** (most extensive for data visualization)
   - Recharts for cost charts
   - Visx for complex visualizations
   - Most libraries built for React first
   
3. **Career value** (portfolio strength)
   - Demonstrating React expertise matters
   - More impressive to show on GitHub
   
4. **Team scalability** (hypothetical future team)
   - Easier to hire React developers
   - Larger community for answers

### Why not alternatives?
- **Vue**: Smaller market, less portfolio value
- **Svelte**: Emerging, not proven in production
- **Angular**: Overkill for dashboard, steep learning curve

## Consequences

### Positive
✅ Largest ecosystem of data viz libraries  
✅ Highest market demand (job security)  
✅ Portfolio looks best to employers  
✅ Large community for help  

### Negative
❌ Slightly larger bundle size (~50kb more than Vue)  
❌ More boilerplate than Vue  
❌ Faster than Svelte but overkill for dashboard  

### Mitigations
- Use code splitting to reduce bundle size
- Use Vite for faster dev server

## Alternatives Considered
1. **Vue 3**: Smaller, easier to learn
   - Why not: Less market demand, fewer visualization libraries
   
2. **Svelte**: Smallest bundle, best performance
   - Why not: Emerging ecosystem, harder to hire for
   
3. **Angular**: Most enterprise
   - Why not: Overkill, steeper learning curve

## Related Decisions
- ADR-002: Use TypeScript (required for React)
- ADR-003: Use TailwindCSS (styling for React components)

---
*Decided by: Noel Khan on November 29, 2026*
*Week: 1*
*Review date: May 2027*
```

---

## ADR-002: Polyglot Backend (Node.js + Python + Go)

```markdown
# ADR-002: Use Polyglot Architecture (Node.js + Python + Go)

## Status
✅ Accepted

## Context
Backend needed to handle:
1. Fast HTTP API gateway (Node.js)
2. AI/ML services (Python)
3. High-performance data correlation (Go - future)

We could use a single language or polyglot.

## Decision
Use **three languages**:
- Node.js for API Gateway (HTTP, JSON, type-safe)
- Python for AI/ML services (ML libraries, data science)
- Go for high-performance services (optional Week 11+)

## Rationale

### Why polyglot?
Each language excels at different things:

**Node.js (API Gateway)**
- Fast JSON handling
- Excellent async/await patterns
- TypeScript for type safety
- Easy deployment
- Good at proxying/routing

**Python (AI/ML Services)**
- Best-in-class ML libraries (scikit-learn, TensorFlow)
- Data science standard
- LLM libraries (LangChain, OpenAI)
- Easier to prototype ML
- Large data science community

**Go (High-performance, Week 11+)**
- Blazing fast for high-volume processing
- Great concurrency
- Single binary deployment
- Used by cloud providers (Kubernetes, Docker)

### Why not single language?
1. **JavaScript for ML?** No good ML libraries, would need WASM
2. **Python for API Gateway?** Slower than Node.js for JSON
3. **Go for ML?** Good but libraries are behind Python

## Consequences

### Positive
✅ Each service uses language best-suited for the job  
✅ ML team can code in Python (the standard)  
✅ API team can use TypeScript (type safety)  
✅ Reflects real production systems  
✅ Demonstrates deep expertise across languages  

### Negative
❌ More operational complexity (3 runtimes)  
❌ Harder to onboard new developers  
❌ Deployment slightly more complex  
❌ Shared utilities harder to implement  

### Mitigations
- Clear service boundaries (gRPC + REST)
- Shared Docker Compose for local dev
- Consistent logging/monitoring across services
- Shared `.env` configuration

## Alternatives Considered
1. **All Node.js**
   - Why not: Would need Python bindings for ML, adds complexity
   
2. **All Python**
   - Why not: Slower for API gateway, less type-safe
   
3. **All Go**
   - Why not: ML libraries immature, learning curve high

## Related Decisions
- ADR-004: Use gRPC for service-to-service (instead of REST everywhere)
- ADR-005: Use Docker Compose for polyglot development

---
*Decided by: Noel Khan on November 29, 2026*
*Week: 1*
*Review date: April 2027*
```

---

## ADR-003: PostgreSQL for Persistent Data

```markdown
# ADR-003: Use PostgreSQL for Primary Database

## Status
✅ Accepted

## Context
Application needs to store:
- Cost metrics (time-series)
- Anomalies and recommendations
- Incidents and resolutions
- User configuration

Alternatives: PostgreSQL, MongoDB, DynamoDB, Cassandra

## Decision
Use **PostgreSQL** as primary database, with:
- Redis for caching
- LanceDB for vector embeddings (Week 7+)

## Rationale

### Why PostgreSQL?
1. **ACID compliance** (data integrity matters for financial data)
2. **JSON support** (flexible schema for metadata)
3. **Excellent time-series** (with proper indexing)
4. **Full-text search** (for incident logs, Week 9+)
5. **Views and CTEs** (complex reporting queries)
6. **Multi-cloud** (available everywhere: AWS RDS, GCP CloudSQL, Azure Database)
7. **Cost** (cheaper than MongoDB for this use case)

### Time-series specific features:
- Native UNIQUE constraints (prevent duplicate metrics)
- Partial indexes (expensive anomalies only)
- Materialized views (pre-calculated reports)

## Consequences

### Positive
✅ ACID guarantees (cost data integrity critical)  
✅ SQL is powerful for analytics  
✅ Great at time-series with proper schema  
✅ Familiar to most developers  
✅ Works across all cloud providers  
✅ Open source (no vendor lock-in)  

### Negative
❌ Not designed for extreme scale (10B+ rows)  
❌ Slower than NoSQL for unstructured data  
❌ Requires schema planning upfront  

### Mitigations
- Proper indexing strategy
- Read replicas for scaling reads (Week 11+)
- Archive old data to Parquet (Week 13+)
- Caching layer (Redis) for hot data

## Schema Decisions (Part of this ADR)
```sql
-- Unique constraint prevents duplicate metrics
CREATE UNIQUE INDEX idx_cost_unique ON cost_metrics(
  timestamp, provider, service, account_id
);

-- Time-based index for range queries
CREATE INDEX idx_cost_time ON cost_metrics(timestamp DESC);

-- JSON index for tag filtering
CREATE INDEX idx_cost_tags ON cost_metrics USING GIN(tags);
```

## Alternatives Considered
1. **MongoDB**: Document store, flexible schema
   - Why not: No ACID by default, slower for time-series, more expensive
   
2. **DynamoDB**: Serverless, pay-per-request
   - Why not: Expensive for read-heavy workloads, AWS-only, complex queries hard
   
3. **Cassandra**: Distributed time-series
   - Why not: Overkill for Week 1-13, complex operations, learning curve

## Related Decisions
- ADR-006: Use Redis for caching hot data
- ADR-007: Use LanceDB for vector embeddings (Week 7+)
- ADR-008: Archive strategy for old data (Week 13+)

---
*Decided by: Noel Khan on November 29, 2026*
*Week: 2*
*Review date: March 2027*
```

---

## ADR-004: Docker Compose for Local Development

```markdown
# ADR-004: Use Docker Compose for Local Development

## Status
✅ Accepted

## Context
Developers need to:
- Run all services locally
- Match production environment closely
- Avoid "works on my machine" syndrome
- Onboard new team members quickly

Options: Docker Compose, Kubernetes (locally), Vagrant, manual setup

## Decision
Use **Docker Compose** for all local development.

Each service gets its own container:
- Frontend (React dev server)
- API Gateway (Node.js)
- Cost Service (Python)
- PostgreSQL
- Redis
- Prometheus (optional)
- Grafana (optional)

## Rationale

### Why Docker Compose?
1. **Near-production parity** (uses actual Dockerfiles)
2. **Easy to understand** (single YAML file)
3. **Industry standard** (most teams use it)
4. **Fast** (startup time is seconds, not minutes)
5. **Reproducible** (same everywhere: Mac, Linux, Windows/WSL)
6. **Career value** (everyone needs to know Docker)

## Consequences

### Positive
✅ All services start with one command: `docker-compose up`  
✅ No manual installation of databases  
✅ Matches production structure  
✅ Easy to add/remove services  
✅ Volume mounts for hot reload  
✅ Network isolation between containers  

### Negative
❌ Requires Docker Desktop/Engine installed  
❌ Slightly heavier than manual setup  
❌ Debugging container issues can be harder  

### Mitigations
- Clear installation instructions
- Health checks on all services
- Good logging (docker-compose logs)
- Troubleshooting guide

## Compose Features Used
```yaml
version: "3.9"

services:
  postgres:
    image: postgres:15-alpine     # Production-like
    volumes:                       # Persistent data
    healthcheck:                   # Tells us when ready
  
  redis:
    image: redis:7-alpine         # Exact version matching
    healthcheck:                   # Services wait for this
  
  cost-service:
    build:                         # Build from Dockerfile
      context: ./src/backend/services/cost_analyzer
    environment:                   # Pass config
    depends_on:                    # Service ordering
      postgres:
        condition: service_healthy # Wait until ready
    volumes:                       # Hot reload for dev
      - ./src/backend/...:/app
      - /app/node_modules         # Named volume to prevent overwrite
```

## Alternatives Considered
1. **Kubernetes locally (k3s, Minikube)**
   - Why not: Overkill for local dev, steep learning curve, slower startup
   
2. **Vagrant + VirtualBox**
   - Why not: Slower boot, more resource-intensive, less standard
   
3. **Manual setup** (install each service)
   - Why not: "Works on my machine" problems, hard to onboard

## Related Decisions
- ADR-005: Version all images explicitly (not `latest`)
- ADR-009: Use profiles for optional services (Prometheus, Grafana)

---
*Decided by: Noel Khan on November 29, 2026*
*Week: 2*
*Review date: April 2027*
```

---

## 🎯 Your ADR Writing Schedule

| Week | ADRs to Write | Topics |
|------|---------------|--------|
| 1-2 | ADR-001 to ADR-010 | Architecture fundamentals |
| 3-4 | ADR-011 to ADR-015 | Cloud API decisions |
| 5-6 | ADR-016 to ADR-020 | ML/AI integration |
| 7-8 | ADR-021 to ADR-025 | Recommendation engine |
| 9-10 | ADR-026 to ADR-030 | SRE decisions |
| 11-12 | ADR-031 to ADR-035 | Kubernetes/Terraform |
| 13 | ADR-036 to ADR-040 | Security & production |

**Total: 40 architecture decisions documented**

---

## 💡 Why This Matters for Your Career

### As a Mid-level Engineer
ADRs show: "I think about trade-offs"

### As a Senior Engineer
ADRs show: "I can explain the 'why' behind decisions"

### As a Staff Engineer
ADRs show: "I guide architecture across the organization"

**When you apply for senior roles and they see 40 ADRs documenting your decisions:**
> "This person doesn't just code—they architect systems."

---

## 🏆 ADR Best Practices

### Do's ✅
- Write ADRs **during** development, not after
- Include trade-offs you considered
- Explain the "why", not just the "what"
- Reference related decisions
- Document consequences (good and bad)
- Number them sequentially (ADR-001, ADR-002, etc)

### Don'ts ❌
- Don't write ADRs for every tiny decision
- Don't pretend there were no trade-offs
- Don't skip the "alternatives considered"
- Don't forget to date them
- Don't treat them as final (can be superseded)

---

## 📊 ADR Impact on Your Interviews

**Without ADRs:**
> Interviewer: "Why did you choose PostgreSQL?"
> You: "Um, seemed like a good choice?"

**With ADRs:**
> Interviewer: "Why did you choose PostgreSQL?"
> You: "Great question. I documented this in ADR-003. Here's why I chose it over MongoDB and DynamoDB..." [Shows trade-off analysis]

**Interviewer reaction:** 😲 "This person thinks like a staff engineer."

---

## 🚀 Start Now: Write Your First ADR

```markdown
# ADR-001: Use React for Frontend

## Status
Accepted

## Context
Needed a frontend framework...

## Decision
Use React + TypeScript

## Rationale
[List your reasons]

## Consequences
[Positive and negative]

## Alternatives Considered
- Vue
- Svelte

---
*Week 1*
*Date: 2026-11-29*
```

**Save as**: `docs/adr/ADR-001-use-react-frontend.md`

Create a folder structure:
```
docs/adr/
├── ADR-001-use-react-frontend.md
├── ADR-002-polyglot-backend.md
├── ADR-003-postgresql-database.md
├── ...
└── INDEX.md  (links to all ADRs)
```

---

## 📚 ADR Index Template

**docs/adr/INDEX.md:**
```markdown
# Architecture Decision Records (ADRs)

## Status Overview
- Accepted: 25
- Proposed: 3
- Superseded: 2
- Deprecated: 1

## By Category

### Foundation (ADR-001 to ADR-010)
- ADR-001: Use React frontend
- ADR-002: Polyglot backend
- ADR-003: PostgreSQL database
- ...

### Cloud Integration (ADR-011 to ADR-015)
- ADR-011: AWS Cost Explorer API
- ADR-012: Multi-cloud support
- ...

## Latest Decisions
- ADR-040 (Week 13): Security hardening approach
- ADR-039 (Week 13): Data retention policy
- ADR-038 (Week 12): Kubernetes network policies
```

---

## 🎓 By the End of Week 13

You'll have:
✅ 40 documented architecture decisions  
✅ All trade-offs explained  
✅ Clear reasoning for every major choice  
✅ Portfolio evidence of senior thinking  

**When hiring managers see this:**
> "This engineer doesn't just ship code—they design systems intentionally."

---

**Start writing ADRs from Week 1. By Week 13, you'll have a playbook of your architectural decisions.** 🏗️

This is how you become a staff engineer. 🚀

