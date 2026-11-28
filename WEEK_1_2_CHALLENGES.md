# Week 1-2 Code Challenges & Solutions

> Build your confidence AND your portfolio, one challenge at a time.

## 🎯 Challenge System

Each challenge:
- **Difficulty**: 🟢 Easy | 🟡 Medium | 🔴 Hard
- **Time**: Estimated hours
- **Skills**: What you'll learn
- **Starter code**: Where to begin
- **Solution**: Example implementation
- **Extension**: Go deeper

---

## ✅ Challenge 1: Welcome to the Dashboard

**Difficulty**: 🟢 Easy | **Time**: 30 minutes

### Your Goal
Customize the dashboard to show your name and add a personal touch.

### Starting Point
File: `src/frontend/pages/CostDashboard.tsx`

### Tasks
1. Change the title from "Cost Dashboard" to "[Your Name]'s Cloud Cost Hub"
2. Add a subtitle with today's date
3. Change one KPI card icon (📊 → 🚀)
4. Update the description text to something personal

### Solution

```typescript
// src/frontend/pages/CostDashboard.tsx
// Around line 60, replace:
<div className="mb-8">
  <h1 className="text-4xl font-bold text-gray-900">Cost Dashboard</h1>
  <p className="text-gray-600 mt-2">AI-Powered Cloud Cost Analytics</p>
</div>

// With:
const today = new Date().toLocaleDateString('en-US', {
  weekday: 'long',
  year: 'numeric',
  month: 'long',
  day: 'numeric'
});

<div className="mb-8">
  <h1 className="text-4xl font-bold text-gray-900">
    🚀 [Your Name]'s Cloud Cost Hub
  </h1>
  <p className="text-gray-600 mt-2">
    AI-Powered Cloud Cost Analytics • {today}
  </p>
</div>
```

Then change the first KPI card:
```typescript
// Find this line:
icon="📊"

// Change to:
icon="🚀"
```

### How to Test
1. `cd src/frontend && npm start`
2. Visit http://localhost:3000
3. See your name and emoji appear
4. Verify the date shows today

### Git Commit
```bash
git add src/frontend/pages/CostDashboard.tsx
git commit -m "chore(dashboard): personalize for user"
```

### Extension Challenge
- Add a "Welcome back!" message with the current time
- Change all card colors (use Tailwind classes like `bg-blue-50`, `bg-green-50`)
- Add a greeting that changes based on time of day ("Good morning", "Good afternoon", etc)

---

## ✅ Challenge 2: Build Your First API Endpoint

**Difficulty**: 🟢 Easy | **Time**: 45 minutes

### Your Goal
Create a new API endpoint that returns your profile information.

### Starting Point
File: `src/backend/api/server.ts`

### Tasks
1. Add endpoint: `GET /api/v1/profile`
2. Returns: `{ name, role, startDate, week: 1, status: "learning" }`
3. Add endpoint: `GET /api/v1/status` that returns current week info
4. Test both endpoints

### Solution

```typescript
// src/backend/api/server.ts
// Add these endpoints after the /health route

/**
 * GET /api/v1/profile
 * Returns your engineer profile
 */
app.get("/api/v1/profile", (req: Request, res: Response) => {
  res.json({
    name: "Your Name",
    role: "Cloud Engineer → Senior Engineer",
    startDate: "2026-11-29",
    experienceYears: 3,
    focus: ["cloud", "ai", "sre"],
    status: "Week 1-2: Foundation",
  });
});

/**
 * GET /api/v1/status
 * Returns current progress info
 */
app.get("/api/v1/status", (req: Request, res: Response) => {
  const startDate = new Date("2026-11-29");
  const today = new Date();
  const daysElapsed = Math.floor(
    (today.getTime() - startDate.getTime()) / (1000 * 60 * 60 * 24)
  );
  const weekNumber = Math.floor(daysElapsed / 7) + 1;

  res.json({
    week: Math.min(weekNumber, 13),
    daysElapsed,
    phase: weekNumber <= 2 ? "Foundation" : "Development",
    nextMilestone: "Complete Week 1-2 challenges",
    tasksCompleted: 2, // Update as you go
    tasksRemaining: 8,
  });
});
```

### How to Test
```bash
# In another terminal:
curl http://localhost:4000/api/v1/profile | jq

curl http://localhost:4000/api/v1/status | jq

# Should see your profile and current week info
```

### Git Commit
```bash
git add src/backend/api/server.ts
git commit -m "feat(api): add profile and status endpoints"
```

### Extension Challenge
- Add `POST /api/v1/notes` to save reflection notes
- Add `GET /api/v1/stats` with challenge completion stats
- Connect profile endpoint to frontend and display on dashboard

---

## ✅ Challenge 3: Connect Frontend to Your API

**Difficulty**: 🟡 Medium | **Time**: 1 hour

### Your Goal
Fetch your profile from the API and display it on the dashboard.

### Starting Point
Files: `src/frontend/pages/CostDashboard.tsx`

### Tasks
1. Create a `useProfile()` custom hook
2. Fetch from `GET /api/v1/profile`
3. Display your name and current week in dashboard header
4. Show progress bar (Week X of 13)

### Solution

```typescript
// src/frontend/src/hooks/useProfile.ts
import { useState, useEffect } from "react";

interface Profile {
  name: string;
  role: string;
  startDate: string;
  focus: string[];
  status: string;
}

export const useProfile = () => {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchProfile = async () => {
      try {
        const response = await fetch("/api/v1/profile");
        if (!response.ok) throw new Error("Failed to fetch profile");
        const data = await response.json();
        setProfile(data);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Unknown error");
      } finally {
        setLoading(false);
      }
    };

    fetchProfile();
  }, []);

  return { profile, loading, error };
};
```

Then in CostDashboard.tsx:

```typescript
import { useProfile } from "../hooks/useProfile";

export const CostDashboard: React.FC = () => {
  const { profile, loading } = useProfile();
  // ... existing code ...

  if (loading) return <div>Loading your profile...</div>;

  return (
    <div className="p-8 bg-gray-50 min-h-screen">
      {/* Header with profile info */}
      <div className="mb-8 flex justify-between items-center">
        <div>
          <h1 className="text-4xl font-bold text-gray-900">
            {profile?.name}'s Cloud Cost Hub
          </h1>
          <p className="text-gray-600 mt-2">{profile?.status}</p>
        </div>
        <div className="text-right">
          <p className="text-sm font-semibold text-gray-600">Week 1 of 13</p>
          <div className="w-32 h-2 bg-gray-200 rounded-full mt-2">
            <div
              className="h-full bg-blue-500 rounded-full"
              style={{ width: "7.7%" }} // 1/13
            ></div>
          </div>
        </div>
      </div>

      {/* Rest of component */}
      {/* ... */}
    </div>
  );
};
```

### How to Test
1. Start API: `make api-server` (in one terminal)
2. Start Frontend: `make frontend` (in another terminal)
3. Visit http://localhost:3000
4. See your name and progress bar appear

### Git Commit
```bash
git add src/frontend/src/hooks/useProfile.ts
git add src/frontend/pages/CostDashboard.tsx
git commit -m "feat(frontend): integrate profile API and show progress"
```

### Extension Challenge
- Add a progress card showing weekly milestones
- Display your tech focus areas with icons
- Show countdown to next week milestone

---

## ✅ Challenge 4: Write Your First Test

**Difficulty**: 🟡 Medium | **Time**: 1 hour

### Your Goal
Write unit tests for your new API endpoints.

### Starting Point
File: `src/backend/api/tests/health.test.ts` (create this)

### Tasks
1. Test `/api/v1/health` returns 200
2. Test `/api/v1/profile` returns valid profile
3. Test `/api/v1/status` returns week info
4. Run tests and see them pass

### Solution

```typescript
// src/backend/api/tests/health.test.ts
import request from "supertest";
import app from "../server";

describe("Health & Status Endpoints", () => {
  describe("GET /health", () => {
    it("should return 200 with healthy status", async () => {
      const response = await request(app).get("/health");

      expect(response.status).toBe(200);
      expect(response.body.status).toBe("healthy");
      expect(response.body.service).toBe("api-gateway");
    });

    it("should include timestamp", async () => {
      const response = await request(app).get("/health");
      expect(response.body.timestamp).toBeDefined();
    });
  });

  describe("GET /api/v1/profile", () => {
    it("should return user profile", async () => {
      const response = await request(app).get("/api/v1/profile");

      expect(response.status).toBe(200);
      expect(response.body.name).toBeDefined();
      expect(response.body.role).toBeDefined();
      expect(response.body.focus).toBeInstanceOf(Array);
    });

    it("profile should contain required fields", async () => {
      const response = await request(app).get("/api/v1/profile");
      const { name, role, startDate, focus, status } = response.body;

      expect(name).toBeTruthy();
      expect(role).toContain("Engineer");
      expect(focus).toContain("cloud");
      expect(status).toBeTruthy();
    });
  });

  describe("GET /api/v1/status", () => {
    it("should return current week status", async () => {
      const response = await request(app).get("/api/v1/status");

      expect(response.status).toBe(200);
      expect(response.body.week).toBeGreaterThanOrEqual(1);
      expect(response.body.week).toBeLessThanOrEqual(13);
    });

    it("should calculate days elapsed correctly", async () => {
      const response = await request(app).get("/api/v1/status");

      expect(response.body.daysElapsed).toBeGreaterThanOrEqual(0);
      expect(response.body.phase).toMatch(/Foundation|Development|Production/);
    });
  });
});
```

### How to Test
```bash
cd src/backend/api
npm install supertest  # If not already installed
npm test

# Should see all tests pass
```

### Git Commit
```bash
git add src/backend/api/tests/health.test.ts
git commit -m "test(api): add unit tests for profile endpoints"
```

### Extension Challenge
- Add error case tests (what if API fails?)
- Test edge cases (week 0, week 14)
- Add performance tests (responses should be < 100ms)

---

## ✅ Challenge 5: Deploy to Docker (Hard Mode)

**Difficulty**: 🔴 Hard | **Time**: 2 hours

### Your Goal
Build and run your app in Docker containers (understand production deployment).

### Starting Point
Files: `Dockerfile` (already created for each service)

### Tasks
1. Build Docker images: `docker build -t cloud-ops-api src/backend/api/`
2. Run container locally and verify it works
3. Write a simple `docker-compose` override for testing
4. Connect all containers and verify they communicate

### Solution

```bash
# Build all images
docker build -t cloud-ops-api ./src/backend/api
docker build -t cloud-ops-frontend ./src/frontend
docker build -t cloud-ops-cost ./src/backend/services/cost_analyzer

# Test API container
docker run -p 4000:4000 -e NODE_ENV=development cloud-ops-api

# In another terminal
curl http://localhost:4000/health
# Should see: { "status": "healthy", ... }

# Test cost service
docker run -p 8000:8000 cloud-ops-cost

# In another terminal
curl http://localhost:8000/health
# Should see: { "status": "healthy", ... }
```

### Understanding Docker
```dockerfile
# This is in Dockerfile

FROM node:18-alpine              # Start with Node.js image
WORKDIR /app                     # Set working directory
COPY package*.json ./            # Copy dependencies
RUN npm ci                       # Install them
COPY . .                         # Copy your code
EXPOSE 4000                      # Expose port
CMD ["node", "dist/server.js"]   # Run your app
```

**Key concepts:**
- **Layer caching**: Each `RUN` creates a layer
- **Multi-stage builds**: Reduce final image size
- **Health checks**: Container knows if it's ready

### How to Test
```bash
# Full stack in Docker
docker-compose up

# In another terminal
docker-compose ps          # See all containers
docker-compose logs -f     # Watch logs

# Test endpoints
curl http://localhost:4000/health
curl http://localhost:3000           # Frontend
```

### Git Commit
```bash
git add Dockerfile* docker-compose.yml
git commit -m "infra(docker): containerize all services"
```

### Extension Challenge
- Add Docker Compose profiles for different environments
- Create a `.dockerignore` file (like `.gitignore` for Docker)
- Build multi-stage Dockerfile for smaller production images
- Write a script to push images to a registry

---

## 🎓 Challenge Progression

```
Challenge 1 (Easy)      → Understand React components
                        ↓
Challenge 2 (Easy)      → Understand Express API patterns
                        ↓
Challenge 3 (Medium)    → Connect frontend ↔ backend
                        ↓
Challenge 4 (Medium)    → Write production tests
                        ↓
Challenge 5 (Hard)      → Deploy in Docker
```

Each builds on previous knowledge.

---

## 📊 Tracking Your Progress

Create `docs/CHALLENGES_PROGRESS.md`:

```markdown
# Challenge Progress

## Week 1-2 Challenges

| # | Challenge | Status | Date | Time | Notes |
|---|-----------|--------|------|------|-------|
| 1 | Welcome Dashboard | ✅ Done | 11/29 | 25m | Used emoji, added date |
| 2 | API Endpoints | ✅ Done | 11/29 | 40m | Added profile + status |
| 3 | Frontend Integration | 🔄 In Progress | 11/30 | - | Working on custom hook |
| 4 | Unit Tests | ⬜ Pending | - | - | Will start tomorrow |
| 5 | Docker Deployment | ⬜ Pending | - | - | Week 2 goal |

**Total Time Invested**: ~2 hours
**Concepts Learned**: React, Express, Custom hooks, Testing basics
**Next Steps**: Complete Challenge 3, then move to Challenge 4
```

---

## 🏆 Bonus: The "Portfolio Portfolio"

After completing all 5 challenges, you have:

✅ Working dashboard with personalization  
✅ Custom API endpoints  
✅ Frontend-backend integration  
✅ Unit tests  
✅ Docker containers  

**Show this to senior engineers:**
> "I built this in Week 1-2. Each component talks to the others. It's tested, containerized, and production-ready. By Week 13, it'll be a full platform."

**They see**: You understand fullstack, testing, and deployments.

---

## 🎯 This Week's Goal

```
Monday:    Challenge 1 ✅
Tuesday:   Challenge 2 ✅
Wednesday: Challenge 3 (frontend integration)
Thursday:  Challenge 4 (testing)
Friday:    Challenge 5 (Docker)
```

**By Friday: You've shipped 5 features across the full stack.**

---

## 💡 Remember

- Each challenge is a Git commit
- Each commit is portfolio evidence
- By Week 13, you have 100+ commits
- Each tells a story of growth

**Start now. Commit often. Keep shipping.** 🚀

---

**Challenge 1 awaits.** Go customize that dashboard! 👉 `src/frontend/pages/CostDashboard.tsx`
