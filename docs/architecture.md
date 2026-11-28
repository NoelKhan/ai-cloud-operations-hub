# System Architecture: AI-Powered Cloud Operations Hub

## 1. High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      Client Layer                            │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │ React        │  │ Mobile Web   │  │ CLI Tools    │       │
│  │ Dashboard    │  │ Progressive  │  │ (optional)   │       │
│  └──────────────┘  └──────────────┘  └──────────────┘       │
└──────────────────────┬──────────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────────────┐
│                    API Gateway                               │
│  ┌────────────────────────────────────────────────────────┐  │
│  │ Node.js Express + GraphQL (port 4000)                 │  │
│  │ - REST endpoints for cost data                        │  │
│  │ - GraphQL for complex queries                         │  │
│  │ - WebSocket for real-time updates                    │  │
│  │ - Authentication & Authorization (JWT)               │  │
│  └────────────────────────────────────────────────────────┘  │
└──────────────────────┬──────────────────────────────────────┘
                       │
        ┌──────────────┼──────────────┐
        │              │              │
   ┌────▼────┐  ┌─────▼─────┐  ┌────▼─────┐
   │ Cost    │  │ Incident  │  │Automation│
   │Service  │  │ Service   │  │Service   │
   │(Python) │  │(Python)   │  │(Go)      │
   └────┬────┘  └─────┬─────┘  └────┬─────┘
        │             │             │
        └─────────────┼─────────────┘
                      │
        ┌─────────────┴──────────────┐
        │                            │
   ┌────▼────────┐           ┌──────▼─────┐
   │ PostgreSQL  │           │ Redis      │
   │ Time-series │           │ Cache &    │
   │ metrics &   │           │ Job queue  │
   │ config      │           │ (Bull)     │
   └────┬────────┘           └──────┬─────┘
        │                           │
        └───────────────┬───────────┘
                        │
        ┌───────────────┴────────────────┐
        │                                │
   ┌────▼─────────────┐    ┌────────────▼──────┐
   │ Cloud APIs       │    │ LLM Services       │
   │ - AWS SDK        │    │ - OpenAI           │
   │ - GCP SDK        │    │ - LangChain        │
   │ - Azure SDK      │    │ - Vector DB        │
   │                  │    │ - Embeddings       │
   └──────────────────┘    └────────────────────┘
```

## 2. Data Flow: Cost Analysis Example

```
1. Daily Job Trigger (2 AM UTC)
   └─> Bull Queue in Redis
       └─> Python Cost Service

2. Cost Service
   └─> AWS Cost Explorer API
   └─> Parse cost data (by service, tag, account)
   └─> Calculate daily deltas
   └─> Store in PostgreSQL

3. Anomaly Detection (Python)
   └─> Load historical data
   └─> Run isolation forest ML model
   └─> Score current day for anomalies
   └─> Store results in PostgreSQL

4. Frontend Polling (React)
   └─> Query API for cost data
   └─> Subscribe to WebSocket for anomaly alerts
   └─> Render dashboard with TrendChart
   └─> Display alerts banner

5. Alert System
   └─> If anomaly_score > threshold
       └─> Send email notification
       └─> Call LLM for analysis summary
       └─> Display in dashboard

Time: 15 seconds for cost fetch → 2 minutes for anomaly calc → 5 minutes for LLM summary
```

## 3. Technology Decisions & Trade-offs

### Frontend: React + TypeScript + TailwindCSS
**Decision**: React for dashboard, not Vue or Svelte

**Rationale**:
- Largest ecosystem for data visualization (Recharts, D3.js, Visx)
- Senior roles expect React expertise
- TypeScript enforces reliability in data-heavy app
- TailwindCSS for consistent styling without custom CSS

**Trade-off**:
- Heavier bundle size than Svelte
- More boilerplate than Vue
- **But**: Better for portfolio (more companies use React)

**Alternatives considered**:
- Vue: Smaller learning curve, but less market demand
- Svelte: Smaller bundle, but emerging ecosystem

---

### Backend: Node.js (API) + Python (AI/ML)

**Decision**: Polyglot backend

**Rationale**:
- **Node.js for API**: Fast JSON handling, easy async, TypeScript support
- **Python for ML/AI**: Better libraries (scikit-learn, LangChain), data science standard
- **Go for high-perf** (optional Week 11): Concurrency for correlation engine

**Trade-off**:
- More operational complexity (multiple runtimes)
- Deployment slightly harder than single language
- **But**: Reflects real production systems; demonstrates versatility

**Service boundaries**:
```
Node.js API ←─HTTP─→ Python Cost Service
                  ←─HTTP─→ Python Incident Service  
                  ←─gRPC─→ Go Automation Service
```

---

### Database: PostgreSQL + Redis + LanceDB

**Decision**: Three database systems

**Rationale**:
- **PostgreSQL**: ACID for cost data, strong schema, great JSON support
- **Redis**: Session cache, job queue (Bull), rate limiting
- **LanceDB**: Vector database for embeddings (cost pattern similarity)

**Schema Design**:
```sql
-- Cost metrics (time-series)
CREATE TABLE cost_metrics (
  id UUID PRIMARY KEY,
  timestamp TIMESTAMP NOT NULL,
  provider VARCHAR(10), -- 'aws', 'gcp', 'azure'
  service VARCHAR(50),   -- 'ec2', 'rds', 'compute'
  cost_usd DECIMAL(10,2),
  tags JSONB,            -- {'env': 'prod', 'team': 'platform'}
  UNIQUE(timestamp, provider, service)
);
CREATE INDEX idx_cost_timestamp ON cost_metrics(timestamp DESC);

-- Anomalies detected
CREATE TABLE anomalies (
  id UUID PRIMARY KEY,
  metric_id UUID REFERENCES cost_metrics,
  anomaly_score FLOAT,  -- 0-1
  confidence FLOAT,     -- 0-1
  detected_at TIMESTAMP,
  addressed BOOLEAN DEFAULT FALSE
);

-- Recommendations
CREATE TABLE recommendations (
  id UUID PRIMARY KEY,
  anomaly_id UUID REFERENCES anomalies,
  recommendation TEXT,
  estimated_savings DECIMAL(10,2),
  priority VARCHAR(10), -- 'low', 'medium', 'high'
  created_at TIMESTAMP
);
```

---

### ML Models: scikit-learn + OpenAI API

**Decision**: OSS for cost anomalies, commercial API for summaries

**Rationale**:
- **Isolation Forest**: Well-tested, unsupervised, works with limited training data
- **OpenAI GPT-4o**: Better summaries than locally-hosted LLMs, production-proven
- Cost: ~$5-10/month for typical usage

**Model versioning**:
- MLflow for tracking model versions
- Weekly retraining with latest cost data
- A/B test new models before production

---

### Infrastructure: Kubernetes + Terraform + ArgoCD

**Decision**: Cloud-native from day one

**Rationale**:
- **Kubernetes**: Industry standard, works across AWS/GCP/Azure
- **Terraform**: IaC for multi-cloud, enables reproducibility
- **ArgoCD**: GitOps for declarative deployments

**Deployment topology**:
```
┌─ AWS Cluster ─────┐  ┌─ GCP Cluster ─────┐
│ Cost Service      │  │ Incident Service   │
│ API Gateway       │  │ Monitoring         │
└───────────────────┘  └────────────────────┘

Terraform manages both clusters
ArgoCD syncs from git monorepo
```

---

## 4. API Contract

### Cost Service REST Endpoints

```
GET /api/v1/costs
  Query params:
    - start_date: ISO 8601
    - end_date: ISO 8601
    - provider: 'aws' | 'gcp' | 'azure' | 'all'
    - group_by: 'service' | 'tag' | 'account'
  
  Response:
  {
    "total_cost": 1234.56,
    "currency": "USD",
    "breakdown": [
      {
        "category": "EC2",
        "cost": 500.00,
        "trend": "up" // "up" | "down" | "flat"
      }
    ],
    "anomalies": [
      {
        "timestamp": "2026-11-29T00:00:00Z",
        "anomaly_score": 0.92,
        "likely_cause": "EC2 instance types changed"
      }
    ]
  }

GET /api/v1/recommendations
  Response:
  {
    "recommendations": [
      {
        "id": "rec_123",
        "title": "Right-size RDS instances",
        "savings": 2000,
        "roi_months": 1.5,
        "confidence": 0.85
      }
    ]
  }

POST /api/v1/costs/analyze
  Body: { query: "Why did costs spike on Nov 20?" }
  
  Response:
  {
    "analysis": "EC2 costs increased 40% due to 10 new r5.2xlarge instances...",
    "confidence": 0.88
  }
```

### GraphQL Schema (Alternative)

```graphql
type Query {
  costs(
    startDate: DateTime!
    endDate: DateTime!
    provider: CloudProvider
  ): CostBreakdown
  
  anomalies(severity: SeverityLevel): [Anomaly!]!
  recommendations: [Recommendation!]!
}

type CostBreakdown {
  total: Float!
  byService: [ServiceCost!]!
  byAccount: [AccountCost!]!
  trend: TrendAnalysis!
}

type Anomaly {
  id: ID!
  timestamp: DateTime!
  score: Float! # 0-1
  description: String!
}
```

---

## 5. Security Architecture

### Authentication
```
Client Login
  ↓
JWT token (expires 24h)
  ↓
Stored in httpOnly cookie
  ↓
All API requests include JWT in Authorization header
  ↓
API validates signature + expiry
```

### Authorization (RBAC)
```
Roles:
- admin: All access
- platform-lead: View all costs, approve recommendations
- team-lead: View team costs only
- engineer: View team costs (read-only)

Implemented with JWT claims:
{
  "sub": "user_id",
  "role": "platform-lead",
  "teams": ["platform", "infra"],
  "exp": 1234567890
}
```

### Secret Management
```
Environment variables (dev/staging):
  - DATABASE_URL
  - AWS_SECRET_KEY
  - OPENAI_API_KEY
  
Production (Kubernetes Secrets):
  - mounted as volumes
  - rotated every 30 days
  - audited in CloudWatch/GCP Logging
```

---

## 6. Deployment Architecture

### Development (Local)
```bash
docker-compose up
# Spins up:
# - PostgreSQL (port 5432)
# - Redis (port 6379)
# - Node API (port 4000)
# - React dev server (port 3000)
```

### Staging (Single-cloud, AWS)
```
EC2 Bastion → EKS Cluster
  ├─ API (3 replicas)
  ├─ Cost Service (2 replicas)
  ├─ Incident Service (2 replicas)
  ├─ PostgreSQL RDS
  └─ ElastiCache Redis
```

### Production (Multi-cloud)
```
AWS Primary Region
  ├─ EKS us-east-1 (active)
  ├─ RDS Multi-AZ
  └─ CloudFront CDN

GCP Secondary (read-only replica for disaster recovery)
  ├─ GKE us-central1
  └─ CloudSQL replica
```

---

## 7. Observability Stack

### Metrics (Prometheus)
```yaml
Scrape targets:
  - api:9090/metrics (HTTP request latency, error rate)
  - cost-service:9091/metrics (ML model accuracy, data freshness)
  - postgres:9187/metrics (query latency, connection count)
  - redis:9121/metrics (evictions, memory usage)

Key alerts:
  - CostFetchFailed (> 1 failure in 5 min)
  - AnomalyDetectionLatency (> 5 min)
  - APIErrorRate (> 1%)
```

### Logs (ELK Stack)
```
Elasticsearch indices:
  - logs-api-{date}
  - logs-cost-service-{date}
  - logs-incident-service-{date}

Log level: INFO (DEBUG in dev)
Retention: 30 days hot, 90 days archive
```

### Traces (OpenTelemetry)
```
Trace all requests end-to-end:
  Frontend request
    └─> API (Node.js)
        └─> Cost Service (Python)
            └─> PostgreSQL query
            └─> LLM API call

Collected in Jaeger for visualization
```

---

## 8. Scaling Considerations

### Year 1 Scaling Assumptions
```
Month 1-3: Single-cloud, 1-2 services
Month 4-9: Multi-cloud, 3-4 services, ~10K requests/day
Month 10-12: Enterprise scale, ~100K requests/day, multi-region

Scaling actions:
- Month 3: Upgrade PostgreSQL to RDS Multi-AZ
- Month 6: Add read replicas for reporting queries
- Month 9: Migrate to Kubernetes for auto-scaling
- Month 12: Add global load balancing (CloudFront/Cloud CDN)
```

### Cost Estimation
```
Development (Month 1): ~$50/month
  - AWS: Cognito, small RDS, Lambda (cost jobs)
  - LLM API: ~$5

Staging (Month 3): ~$300/month
  - AWS: EKS (3 nodes), RDS, ALB
  - GCP: Cloud Run for async jobs
  
Production (Month 12): ~$2000/month
  - Multi-cloud infrastructure
  - LLM API calls: ~$500
  - Data storage & backups: ~$300
```

---

## 9. Future Architecture Decisions (Q2+)

### Message Queue (Q2)
```
Current: Redis Bull (single node)
Future: RabbitMQ or AWS SQS for distributed processing

Decision trigger: >100 concurrent jobs
```

### ML Platform (Q3)
```
Current: Models in Python files
Future: MLflow + Kubeflow for model serving

Decision trigger: Multiple ML models in production
```

### GraphQL Federation (Q4)
```
Current: REST API
Future: GraphQL with federation if integrating with other services

Decision trigger: Building internal service mesh
```

---

## 10. Architecture Review Cadence

- **Monthly**: Review performance metrics, identify bottlenecks
- **Quarterly**: Revisit scaling assumptions, update capacity plan
- **Semi-annually**: Major architecture decisions, tech stack re-evaluation

---

**Last Updated**: November 29, 2026  
**Next Review**: December 20, 2026 (after Week 2 deliverables)
