/**
 * API Gateway - Node.js Express Server
 * Serves React frontend, routes to microservices, handles auth
 *
 * Week 1-2: Basic setup with health check
 * Week 3-4: Integrate cost service
 * Week 5+: Add GraphQL, authentication, caching
 */

import express, { Express, Request, Response } from "express";
import cors from "cors";
import helmet from "helmet";
import dotenv from "dotenv";
import axios from "axios";

dotenv.config();

const app: Express = express();
const PORT = process.env.PORT || 4000;

// Cost service URL
const COST_SERVICE_URL = process.env.COST_SERVICE_URL || "http://localhost:8000";

// Middleware
app.use(helmet());
app.use(cors());
app.use(express.json());

// Request logging
app.use((req, res, next) => {
  console.log(`${req.method} ${req.path}`);
  next();
});

// Health check
app.get("/health", (req: Request, res: Response) => {
  res.json({
    status: "healthy",
    service: "api-gateway",
    timestamp: new Date().toISOString(),
  });
});

// Ready check (all dependencies up?)
app.get("/ready", async (req: Request, res: Response) => {
  try {
    // Check cost service
    await axios.get(`${COST_SERVICE_URL}/health`, { timeout: 2000 });

    // TODO: Check database, cache, other services

    res.json({
      status: "ready",
      dependencies: {
        cost_service: "up",
        // database: "up",
        // cache: "up",
      },
    });
  } catch (error) {
    res.status(503).json({
      status: "not ready",
      error: String(error),
    });
  }
});

// ============================================
// Cost API Routes (proxy to cost service)
// ============================================

/**
 * GET /api/v1/costs
 * Query parameters:
 *   - start_date: ISO 8601
 *   - end_date: ISO 8601
 *   - provider: 'aws' | 'gcp' | 'azure' | 'all'
 *   - group_by: 'service' | 'tag' | 'account'
 */
app.get("/api/v1/costs", async (req: Request, res: Response) => {
  try {
    const { start_date, end_date, provider = "aws" } = req.query;

    const response = await axios.post(`${COST_SERVICE_URL}/analyze/costs`, {
      start_date,
      end_date,
      provider,
    });

    res.json(response.data);
  } catch (error) {
    console.error("Error fetching costs:", error);
    res.status(500).json({ error: "Failed to fetch costs" });
  }
});

/**
 * GET /api/v1/recommendations
 * Returns AI-powered cost optimization recommendations
 */
app.get("/api/v1/recommendations", async (req: Request, res: Response) => {
  try {
    const response = await axios.post(
      `${COST_SERVICE_URL}/analyze/optimize`
    );

    res.json(response.data);
  } catch (error) {
    console.error("Error fetching recommendations:", error);
    res.status(500).json({ error: "Failed to fetch recommendations" });
  }
});

/**
 * POST /api/v1/costs/analyze
 * Natural language cost analysis using LLM
 *
 * Body: { query: string }
 * Example: "Why did costs spike on Nov 20?"
 */
app.post("/api/v1/costs/analyze", async (req: Request, res: Response) => {
  try {
    const { query } = req.body;

    if (!query) {
      return res.status(400).json({ error: "query parameter required" });
    }

    const response = await axios.post(`${COST_SERVICE_URL}/analyze/explain`, {
      query,
    });

    res.json(response.data);
  } catch (error) {
    console.error("Error analyzing costs:", error);
    res.status(500).json({ error: "Failed to analyze costs" });
  }
});

/**
 * POST /api/v1/anomalies
 * Detect anomalies in historical cost data
 */
app.post("/api/v1/anomalies", async (req: Request, res: Response) => {
  try {
    const { historical_days = 30, threshold = 0.75 } = req.body;

    const response = await axios.post(
      `${COST_SERVICE_URL}/analyze/anomalies`,
      { historical_days, threshold }
    );

    res.json(response.data);
  } catch (error) {
    console.error("Error detecting anomalies:", error);
    res.status(500).json({ error: "Failed to detect anomalies" });
  }
});

// ============================================
// GraphQL Endpoint (stubbed for Week 3-4)
// ============================================

/**
 * POST /graphql
 * GraphQL endpoint for complex queries
 *
 * Week 3-4: Stub
 * Week 7-8: Implement full GraphQL schema with apollo-server
 */
app.post("/graphql", (req: Request, res: Response) => {
  res.status(501).json({
    error: "GraphQL endpoint coming in Week 3-4",
  });
});

// ============================================
// WebSocket Events (stubbed for Week 5-6)
// ============================================

// TODO: Implement WebSocket for real-time cost updates
// - Cost updates as they're fetched
// - Anomaly alerts
// - LLM analysis completions

// ============================================
// Error handling
// ============================================

app.use((req: Request, res: Response) => {
  res.status(404).json({
    error: "Not found",
    path: req.path,
  });
});

// Start server
app.listen(PORT, () => {
  console.log(
    `✅ API Gateway running on http://localhost:${PORT}`
  );
  console.log(
    `📊 Cost Service: ${COST_SERVICE_URL}`
  );
  console.log(
    `🏥 Health check: http://localhost:${PORT}/health`
  );
});

export default app;
