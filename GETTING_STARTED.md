# Getting Started: AI-Powered Cloud Operations Hub

> Your journey to becoming a fullstack cloud engineer with AI integration skills starts here.

## 📋 Prerequisites

Before you begin, ensure you have:

### System Requirements
- **OS**: macOS, Linux, or Windows (with WSL2)
- **RAM**: 8GB minimum (16GB recommended)
- **Disk**: 10GB free space

### Software
- **Node.js**: 18.0+ ([download](https://nodejs.org/))
- **Python**: 3.11+ ([download](https://www.python.org/))
- **Docker**: 20.10+ ([download](https://www.docker.com/))
- **Docker Compose**: 2.0+ (included with Docker Desktop)
- **Git**: 2.30+ ([download](https://git-scm.com/))

### Cloud Credentials (Optional for now)
- **AWS**: Access key + secret key (get from IAM console)
- **OpenAI API Key**: For LLM features (get from [openai.com](https://openai.com/api/))

**Don't have these yet?** No problem! You can run the basic setup without cloud credentials. Add them later when you reach Week 3-4.

---

## 🚀 Quick Start (5 minutes)

### 1. Clone & Navigate
```bash
cd /path/to/ai-cloud-operations-hub
```

### 2. Create Environment File
```bash
cp .env.example .env
# Leave credentials empty for now — we'll add them in Week 3-4
```

### 3. Install Dependencies
```bash
make setup
```

This will:
- Install Node.js dependencies (API + frontend)
- Install Python dependencies (cost analyzer)
- Create necessary directories
- Validate your setup

### 4. Start Development Environment
```bash
make dev
```

This will start:
- **PostgreSQL** database (port 5432)
- **Redis** cache (port 6379)
- **Python Cost Service** (port 8000)
- **Node.js API** (port 4000)
- **React Frontend** (port 3000)

### 5. Access the Application
- **Frontend**: http://localhost:3000
- **API**: http://localhost:4000
- **Cost Service**: http://localhost:8000
- **Docs**: http://localhost:8000/docs (Swagger UI)

**🎉 Congratulations!** Your local development environment is running.

---

## 📂 Project Structure Explained

```
ai-cloud-operations-hub/
├── src/
│   ├── frontend/                 # React dashboard (TypeScript)
│   │   ├── pages/
│   │   │   └── CostDashboard.tsx # Main dashboard (you'll start here)
│   │   ├── components/           # Reusable UI components
│   │   └── hooks/                # Custom React hooks
│   │
│   ├── backend/
│   │   ├── api/                 # Node.js Express gateway
│   │   │   ├── server.ts        # Main server entry point
│   │   │   └── routes/          # API endpoints
│   │   │
│   │   └── services/            # Microservices
│   │       └── cost_analyzer/   # Python ML service
│   │           ├── main.py      # FastAPI server
│   │           └── tests/       # Unit & integration tests
│   │
│   └── libs/                     # Shared utilities (future)
│
├── infra/
│   ├── kubernetes/              # K8s manifests (Week 11+)
│   ├── terraform/               # Infrastructure as Code (Week 11+)
│   └── monitoring/              # Prometheus, Grafana setup
│
├── docs/
│   ├── 3MONTH_ROADMAP.md        # Week-by-week learning plan ⭐
│   ├── architecture.md          # System design decisions
│   └── ai-workflows.md          # AI integration guide
│
├── Makefile                      # Automation commands
├── docker-compose.yml           # Local dev setup
└── .env.example                 # Environment variables template
```

**Key files to explore:**
1. `docs/3MONTH_ROADMAP.md` — Your learning schedule
2. `docs/architecture.md` — Why design choices were made
3. `src/frontend/pages/CostDashboard.tsx` — Where you'll start coding

---

## 🎓 Week 1-2: Your First Tasks

You're in **Week 1-2** right now. Your goals:

### 1. Understand the Architecture (30 min)
Read `docs/architecture.md`, specifically:
- Section 1: High-level architecture diagram
- Section 3: Technology decisions
- Section 4: API contract

### 2. Explore the Codebase (1 hour)
Run these commands:
```bash
# Check all services are healthy
make health-check

# See cost data (mock)
curl http://localhost:4000/api/v1/costs?start_date=2026-11-01&end_date=2026-11-29&provider=aws

# View API docs
open http://localhost:8000/docs
```

### 3. Modify the Frontend (1 hour)
Edit `src/frontend/pages/CostDashboard.tsx`:
- Change the title color
- Add your name to the welcome message
- Modify a card background color
- **Commit this change**: Practice your git workflow

**Example commit:**
```bash
git add src/frontend/pages/CostDashboard.tsx
git commit -m "chore(frontend): customize dashboard header"
```

### 4. Add an API Endpoint (1 hour)
Edit `src/backend/api/server.ts`:
- Add a new endpoint: `GET /api/v1/status`
- Returns your name and date
- Call it from frontend

**Example:**
```typescript
app.get("/api/v1/status", (req, res) => {
  res.json({ 
    name: "Your Name",
    week: 1,
    date: new Date().toISOString()
  });
});
```

### 5. Reflect & Document (30 min)
Create `docs/WEEK_1_NOTES.md`:
- What was confusing?
- What surprised you?
- What do you want to explore next?

---

## 🔧 Useful Commands

```bash
# Development
make dev              # Start all services
make dev-stop         # Stop all services
make dev-logs         # View logs

# Testing
make test             # Run all tests
make lint             # Check code quality

# Individual Services
make api-server       # Just Node.js API
make cost-service     # Just Python service
make frontend         # Just React

# Debugging
make health-check     # Check all services are up
make db-seed          # Add sample data (Week 3+)

# Cleanup
make clean            # Remove build artifacts
```

**Stuck?** Run `make help` to see all available commands.

---

## 🐛 Troubleshooting

### "Port 3000 already in use"
```bash
# Find what's using port 3000
lsof -i :3000
# Kill it
kill -9 <PID>
# Or use a different port
PORT=3001 make frontend
```

### "Cannot connect to Docker daemon"
```bash
# Start Docker Desktop or Docker daemon
# macOS: open -a Docker
# Linux: sudo systemctl start docker
```

### "ModuleNotFoundError: No module named 'fastapi'"
```bash
# Install Python dependencies
pip install -r src/backend/services/cost_analyzer/requirements.txt
```

### "npm: command not found"
```bash
# Install Node.js from https://nodejs.org/
# Or use nvm: https://github.com/nvm-sh/nvm
nvm install 18
nvm use 18
```

### Database connection errors
```bash
# Reset database
docker-compose down -v
docker-compose up postgres
# Wait 10 seconds for it to start
```

---

## 📚 Learning Resources

### This Week (Week 1-2)
- **Architecture**: Read `docs/architecture.md` sections 1-3
- **Frontend**: React docs → useState & useEffect patterns
- **Backend**: Express.js tutorial (TypeScript version)
- **Cloud**: AWS Free Tier overview

### Next Week (Week 3-4)
- **Cloud APIs**: AWS Cost Explorer API documentation
- **Data**: Time-series database patterns
- **Frontend**: Data visualization with Recharts

---

## 🤔 Common Questions

**Q: Can I use Windows?**
A: Yes! Install WSL2 and Docker Desktop for Windows. All commands remain the same.

**Q: Do I need AWS credentials right now?**
A: No! Week 1-2 uses mock data. Add credentials in Week 3 when fetching real costs.

**Q: How much time will this take?**
A: 13 weeks, ~8-12 hours/week. Feel free to adjust pacing. Quality > Speed.

**Q: Can I skip parts of the roadmap?**
A: Yes, but it's designed sequentially. Each week builds on the previous. If you skip Week 7, recommendations won't work.

**Q: What if I get stuck?**
A: 1) Check troubleshooting section 2) Review `docs/architecture.md` 3) Check `docs/3MONTH_ROADMAP.md` for the specific week

---

## ✅ Week 1-2 Checklist

Before moving to Week 3:

- [ ] All services running (`make health-check` returns all green)
- [ ] Frontend loads without errors (http://localhost:3000)
- [ ] API returns cost data (curl command works)
- [ ] Modified dashboard component and committed it
- [ ] Added a simple API endpoint
- [ ] Created `docs/WEEK_1_NOTES.md` with reflections
- [ ] Read `docs/architecture.md` sections 1-5

---

## 🎯 Next Steps

### After Week 1-2 (Before Week 3)
1. **Get AWS Credentials** (if you don't have them)
   - Create AWS Free Tier account: https://aws.amazon.com/free/
   - Create IAM user with Cost Explorer permissions
   - Generate access key + secret key

2. **Get OpenAI API Key** (optional, needed for Week 5+)
   - Sign up at https://openai.com/
   - Create API key
   - Add $5-10 credit for testing

3. **Plan your time**
   - 13 weeks, ~8-12 hours/week
   - Decide: continuous (1 week = 7 days) or flexible (1 week = whenever)
   - Set up calendar reminders for week starts

4. **Share your progress**
   - Create a simple `docs/PROGRESS.md` to track completions
   - Consider a weekly reflection video/blog post
   - This becomes portfolio content!

---

## 📞 Support

**Running into issues?**
1. Check `Troubleshooting` section above
2. Review the week-specific guide in `docs/3MONTH_ROADMAP.md`
3. Check if your `.env` file is correct (`cp .env.example .env`)
4. Run `make clean` and start fresh

**Want to suggest improvements?**
- Add notes to `docs/WEEK_X_NOTES.md`
- Submit PRs to improve documentation
- Track decisions in architecture docs

---

## 🚀 Ready? Let's Go!

```bash
# Start your journey
make dev

# In another terminal, check status
make health-check

# Then:
# 1. Open http://localhost:3000 in browser
# 2. Read docs/3MONTH_ROADMAP.md Week 1-2 section
# 3. Edit src/frontend/pages/CostDashboard.tsx
# 4. Commit your changes
# 5. Share your first PR in your portfolio
```

**Welcome to the most practical cloud engineering education you'll get.** 🎓

---

**Last Updated**: November 29, 2026  
**Status**: Week 1-2 (Foundation Phase)  
**Next Milestone**: Week 3-4 AWS integration complete
