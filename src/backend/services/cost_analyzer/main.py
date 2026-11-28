"""Cost Analysis Service - Main entry point"""
import os
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, List
import asyncio

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import boto3
import httpx

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

app = FastAPI(title="Cost Analysis Service", version="0.1.0")

# AWS Configuration
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
aws_ce_client = boto3.client("ce", region_name=AWS_REGION)

# Database (will integrate in Week 3)
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", 5432)
DB_NAME = os.getenv("DB_NAME", "cloud_ops")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "postgres")

# LLM Configuration
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_API_URL = "https://api.openai.com/v1/chat/completions"


class CostDataRequest(BaseModel):
    """Request to fetch cost data"""
    start_date: str  # ISO 8601
    end_date: str    # ISO 8601
    provider: str = "aws"  # aws, gcp, azure


class CostDataResponse(BaseModel):
    """Cost data response"""
    total_cost: float
    currency: str
    provider: str
    breakdown: List[Dict]
    errors: Optional[List[str]] = None


class AnomalyRequest(BaseModel):
    """Request to detect anomalies"""
    historical_days: int = 30
    threshold: float = 0.75  # anomaly score threshold


@app.get("/health")
async def health_check():
    """Service health check"""
    return {
        "status": "healthy",
        "service": "cost-analyzer",
        "timestamp": datetime.utcnow().isoformat()
    }


@app.post("/analyze/costs", response_model=CostDataResponse)
async def analyze_costs(request: CostDataRequest) -> CostDataResponse:
    """
    Fetch and analyze costs from cloud providers

    Week 3-4 TODO:
    - Implement AWS Cost Explorer API integration
    - Parse cost breakdown by service
    - Calculate daily trends
    - Store results in PostgreSQL
    """
    try:
        logger.info(f"Analyzing costs for {request.provider}: {request.start_date} to {request.end_date}")

        if request.provider == "aws":
            costs = await fetch_aws_costs(request.start_date, request.end_date)
        elif request.provider == "gcp":
            costs = await fetch_gcp_costs(request.start_date, request.end_date)
        elif request.provider == "azure":
            costs = await fetch_azure_costs(request.start_date, request.end_date)
        else:
            raise ValueError(f"Unknown provider: {request.provider}")

        return CostDataResponse(
            total_cost=costs.get("total", 0.0),
            currency="USD",
            provider=request.provider,
            breakdown=costs.get("breakdown", [])
        )

    except Exception as e:
        logger.error(f"Error analyzing costs: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


async def fetch_aws_costs(start_date: str, end_date: str) -> Dict:
    """
    Fetch costs from AWS Cost Explorer API

    Week 3-4 Implementation:
    - Query Cost Explorer for date range
    - Group by service and tags
    - Return structured breakdown
    """
    logger.info(f"Fetching AWS costs for {start_date} to {end_date}")

    # TODO: Implement AWS Cost Explorer query
    # For now, return mock data for testing
    return {
        "total": 1234.56,
        "breakdown": [
            {"service": "EC2", "cost": 500.00, "trend": "up"},
            {"service": "RDS", "cost": 300.00, "trend": "flat"},
            {"service": "S3", "cost": 100.00, "trend": "down"},
            {"service": "Lambda", "cost": 50.00, "trend": "up"},
            {"service": "Other", "cost": 284.56, "trend": "flat"}
        ]
    }


async def fetch_gcp_costs(start_date: str, end_date: str) -> Dict:
    """Fetch costs from GCP Billing API"""
    logger.info(f"Fetching GCP costs for {start_date} to {end_date}")
    # TODO: Implement in Week 5-6
    return {"total": 0, "breakdown": []}


async def fetch_azure_costs(start_date: str, end_date: str) -> Dict:
    """Fetch costs from Azure Cost Management API"""
    logger.info(f"Fetching Azure costs for {start_date} to {end_date}")
    # TODO: Implement in Week 5-6
    return {"total": 0, "breakdown": []}


@app.post("/analyze/anomalies")
async def detect_anomalies(request: AnomalyRequest) -> Dict:
    """
    Detect anomalies in historical cost data

    Week 5-6 TODO:
    - Load historical cost data from PostgreSQL
    - Run isolation forest ML model
    - Score current day for anomalies
    - Return anomalies above threshold
    """
    logger.info(f"Detecting anomalies (historical_days={request.historical_days})")

    # TODO: Implement ML anomaly detection
    return {
        "anomalies": [],
        "score": 0.0,
        "analysis": "No anomalies detected"
    }


@app.post("/analyze/optimize")
async def get_optimization_recommendations() -> Dict:
    """
    Get AI-powered optimization recommendations

    Week 7-8 TODO:
    - Query recent cost patterns
    - Use LLM to generate recommendations
    - Score by ROI and feasibility
    - Return ranked recommendations
    """
    logger.info("Generating optimization recommendations")

    # TODO: Implement LLM-based recommendations
    return {
        "recommendations": [],
        "total_potential_savings": 0.0
    }


async def call_openai_api(prompt: str, model: str = "gpt-4o") -> str:
    """
    Helper to call OpenAI API for analysis summaries

    Week 5-6: Use for cost analysis summaries
    """
    if not OPENAI_API_KEY:
        logger.warning("OpenAI API key not configured")
        return "API analysis unavailable"

    headers = {
        "Authorization": f"Bearer {OPENAI_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.7,
        "max_tokens": 500
    }

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(OPENAI_API_URL, json=payload, headers=headers)
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]
    except Exception as e:
        logger.error(f"OpenAI API error: {str(e)}")
        return f"Analysis failed: {str(e)}"


@app.post("/analyze/explain")
async def explain_costs(query: str) -> Dict:
    """
    Use LLM to explain cost anomalies in natural language

    Week 5-6: Integrate OpenAI for cost analysis
    """
    logger.info(f"Explaining costs: {query}")

    prompt = f"""
    You are a cloud cost optimization expert. A customer is asking about their cloud costs.

    Question: {query}

    Please provide a concise, actionable analysis. Focus on:
    1. Likely root cause
    2. Quick wins to reduce costs
    3. Strategic recommendations

    Keep response under 200 words.
    """

    analysis = await call_openai_api(prompt)

    return {
        "query": query,
        "analysis": analysis,
        "confidence": 0.85  # TODO: Calculate based on data quality
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
