# AI-Powered Cloud Operations Hub

> A living, fullstack platform demonstrating AI-integrated cloud engineering at scale. This project evolves quarterly with new features, integrations, and operational insights.

## Where it stands

This is the foundation stage of the roadmap below.

| Part                    | State                                                                                                                  |
| ----------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| Express API             | Health checks and cost, recommendation, analysis and anomaly routes that forward to the analyzer                       |
| Cost analyzer (FastAPI) | Returns **sample** AWS cost data; anomaly detection and recommendations are stubs; LLM explanations need an OpenAI key |
| Dashboard (React)       | Cost view fed by the API                                                                                               |
| Local stack             | Docker Compose with PostgreSQL and Redis; Prometheus and Grafana with `--profile monitoring`                           |

Terraform, Kubernetes, GraphQL, real cloud billing APIs and the ML features are not built yet.

## 🎯 Vision

Build **production-grade cloud operations tools** that showcase:

- **AI Workflows**: Cost optimization, anomaly detection, incident automation
- **Fullstack Ownership**: React frontend → Node.js/Go backend → Kubernetes → Terraform
- **SRE Excellence**: Observability, incident response, operational automation
- **Senior Engineering**: Architectural decisions, system design, real-world problem solving

## 🚀 Core Modules (Q1-Q4 Rollout)

### Q1: Foundation & Cost Intelligence

- **Cost Analyzer** - AI-powered cloud spend analysis and optimization recommendations
- **Multi-cloud Dashboard** - AWS/GCP/Azure cost visualization
- **Anomaly Detector** - ML models detect unusual spending patterns
- **Tech Stack**: React + TypeScript, Node.js, PostgreSQL, TensorFlow.js

### Q2: Operational Automation

- **LLM-Powered Runbooks** - Generate incident response scripts from logs
- **Alert Aggregator** - Correlate alerts from Prometheus, CloudWatch, Stackdriver
- **Auto-Remediation** - Execute fixes based on detected patterns
- **Tech Stack**: LangChain, OpenAI API, Kubernetes operators

### Q3: SRE & Incident Management

- **Blameless Postmortem Generator** - Automated incident reviews
- **On-call Scheduler** - Fair rotation with conflict detection
- **Metric Baselines** - ML-driven normal ranges for key metrics
- **Tech Stack**: Python microservices, MLflow, event-driven architecture

### Q4: Enterprise Scale & Helpdesk Integration

- **NLP Ticket Router** - Auto-categorize support tickets using LLMs
- **Knowledge Base Search** - RAG-based runbook suggestions (a first pipeline is in [`src/backend/services/runbook_rag`](src/backend/services/runbook_rag/); notes in [docs/llm/RAG.md](docs/llm/RAG.md))
- **Cost Chargeback** - AI-powered resource attribution to teams
- **Multi-tenancy** - Full RBAC and tenant isolation

## 📊 Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    Frontend Layer (React)                    │
│         Dashboard | Cost Analytics | Incident View           │
└────────────────────────┬────────────────────────────────────┘
                         │
┌────────────────────────┴────────────────────────────────────┐
│                   API Gateway (Node.js)                      │
│      GraphQL | REST | WebSocket | AI Endpoints              │
└────────────────────────┬────────────────────────────────────┘
                         │
    ┌────────────────────┼────────────────────┐
    │                    │                    │
┌───▼────────┐  ┌────────▼────────┐  ┌──────▼─────────┐
│ Cost Svc   │  │  Incident Svc   │  │  Automation Svc│
│ (Python)   │  │  (Python)       │  │  (Go)          │
└───────────┬┘  └────────┬────────┘  └───────┬────────┘
            │           │                    │
    ┌───────▼───────────▼────────────────────▼───────┐
    │     Data Layer & ML Models                      │
    │  PostgreSQL | Redis | MLflow | Vector DB       │
    └──────────────────────────────────────────────┬──┘
                                                   │
    ┌──────────────────────────────────────────────▼──┐
    │  Cloud Integrations (AWS/GCP/Azure SDKs)        │
    │  Kubernetes API | Prometheus | Cloud APIs       │
    └───────────────────────────────────────────────┘
```

## 🛠️ Tech Stack Decisions

| Layer         | Technology                                          | Why                                       |
| ------------- | --------------------------------------------------- | ----------------------------------------- |
| Frontend      | React + TypeScript + TailwindCSS                    | Fullstack versatility + modern patterns   |
| Backend       | Node.js (API) + Python (AI) + Go (high-performance) | Polyglot expertise, production-proven     |
| Data          | PostgreSQL + Redis + LanceDB (vectors)              | ACID compliance, caching, semantic search |
| Infra         | Kubernetes + Terraform                              | Multi-cloud, IaC best practices           |
| AI            | OpenAI API + LangChain + scikit-learn               | Production LLMs + OSS for cost analysis   |
| Observability | Prometheus + Grafana + ELK                          | Industry standard for SRE                 |

## 📦 Project Structure

```
ai-cloud-operations-hub/
├── src/
│   ├── frontend/                  # React dashboard
│   └── backend/
│       ├── api/                   # Node.js Express API
│       └── services/
│           └── cost_analyzer/     # Python FastAPI service and its tests
├── infra/
│   ├── database/                  # PostgreSQL schema
│   └── monitoring/                # Prometheus and Grafana config
├── docs/                          # Architecture, roadmap, ADR guide
├── .github/workflows/             # CI
├── Makefile                       # Automation
└── docker-compose.yml             # Local dev setup
```

## 🎓 Learning Outcomes (Why This Project)

What the finished roadmap is meant to exercise:

| Area                    | Skill                                           | Planned in This Project                           |
| ----------------------- | ----------------------------------------------- | ------------------------------------------------- |
| **Cloud Engineering**   | Multi-cloud architectures                       | AWS/GCP/Azure cost APIs, Terraform multi-provider |
| **AI/ML in Production** | LLM workflows, embeddings, fine-tuning          | Cost models, incident correlation, ticket routing |
| **Fullstack Design**    | Frontend ↔ Backend ↔ Data ↔ Infra            | Complete flow from UI to ML predictions           |
| **SRE Practices**       | Observability, incident response, automation    | Monitoring dashboards, runbook generation         |
| **System Architecture** | Microservices, event-driven design, scalability | Service decomposition, async workflows            |
| **DevOps/IaC**          | Kubernetes, Terraform, CI/CD                    | Full deployment pipeline, multi-environment setup |

## 🚦 Getting Started

### Prerequisites

```bash
Node.js 18+, Python 3.11+, Docker, kubectl, terraform
OpenAI API key (cost analyzer needs GPT-4o)
AWS/GCP credentials for cloud integrations
```

### Quick Start (Q1 Setup)

```bash
# Clone and setup
cd ai-cloud-operations-hub
make setup

# Start local dev environment
make dev

# In another terminal, check the services answer
make health-check
```

### Learning Path

1. **Week 1-2**: Understand dashboard architecture → build frontend stub
2. **Week 3-4**: Implement cost analyzer backend → integrate Cloud APIs
3. **Week 5-6**: Add ML anomaly detection → test with real data
4. **Week 7-8**: Deploy to Kubernetes → setup monitoring

## 📖 Documentation

- **[Architecture Guide](./docs/architecture.md)** - System design decisions
- **[3-Month Roadmap](./docs/3MONTH_ROADMAP.md)** - Detailed learning plan

## License

[MIT](LICENSE)
