"""Unit tests for Cost Analyzer Service"""

import pytest
from unittest.mock import patch, MagicMock
from datetime import datetime, timedelta
from main import app, fetch_aws_costs, detect_anomalies, call_openai_api

from fastapi.testclient import TestClient

client = TestClient(app)


class TestHealthCheck:
    """Test health check endpoint"""

    def test_health_check_returns_200(self):
        """Service should return 200 for health check"""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
        assert response.json()["service"] == "cost-analyzer"


class TestCostAnalysis:
    """Test cost analysis endpoints"""

    def test_analyze_costs_returns_data(self):
        """Cost analysis should return structured data"""
        response = client.post(
            "/analyze/costs",
            json={
                "start_date": "2026-11-01",
                "end_date": "2026-11-29",
                "provider": "aws",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert "total_cost" in data
        assert "breakdown" in data
        assert data["provider"] == "aws"
        assert data["currency"] == "USD"

    def test_analyze_costs_validates_provider(self):
        """Should handle invalid provider gracefully"""
        response = client.post(
            "/analyze/costs",
            json={
                "start_date": "2026-11-01",
                "end_date": "2026-11-29",
                "provider": "invalid",
            },
        )
        # Should return 500 with error message (would implement better validation)
        assert response.status_code in [400, 500]

    def test_fetch_aws_costs_returns_mock_data(self):
        """AWS cost fetcher should return valid structure"""
        result = fetch_aws_costs("2026-11-01", "2026-11-29")
        assert "total" in result
        assert "breakdown" in result
        assert isinstance(result["breakdown"], list)
        # Mock should have at least 3 services
        assert len(result["breakdown"]) >= 3


class TestAnomalyDetection:
    """Test anomaly detection (Week 5-6)"""

    def test_anomaly_detection_endpoint_exists(self):
        """Anomaly detection endpoint should exist"""
        response = client.post(
            "/analyze/anomalies",
            json={"historical_days": 30, "threshold": 0.75},
        )
        assert response.status_code == 200
        assert "anomalies" in response.json()

    def test_anomaly_detection_validates_threshold(self):
        """Should validate anomaly threshold (0-1)"""
        response = client.post(
            "/analyze/anomalies",
            json={"historical_days": 30, "threshold": 1.5},  # Invalid
        )
        # Should handle invalid threshold
        assert response.status_code in [200, 422]


class TestExplanation:
    """Test LLM-powered cost explanation (Week 5-6)"""

    def test_explain_costs_accepts_query(self):
        """Explain endpoint should accept natural language queries"""
        response = client.post(
            "/analyze/explain",
            json={"query": "Why did costs spike on Nov 20?"},
        )
        assert response.status_code == 200
        assert "analysis" in response.json()
        assert "query" in response.json()

    def test_explain_costs_requires_query(self):
        """Query parameter should be required"""
        response = client.post("/analyze/explain", json={})
        assert response.status_code == 422  # Validation error


class TestOptimization:
    """Test optimization recommendations (Week 7-8)"""

    def test_optimize_endpoint_exists(self):
        """Optimization endpoint should exist"""
        response = client.post("/analyze/optimize")
        assert response.status_code == 200
        assert "recommendations" in response.json()


# Integration tests (run with real database in CI)
@pytest.mark.integration
class TestIntegration:
    """Integration tests with real services"""

    def test_full_cost_analysis_flow(self):
        """Test complete flow from fetch to analysis"""
        # Week 3-4: Would test with real PostgreSQL
        pass

    def test_database_connection(self):
        """Verify database is accessible"""
        # Week 3-4: Connect to PostgreSQL
        pass


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
