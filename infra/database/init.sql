-- PostgreSQL Initialization Script
-- Week 1-2: Foundation schema
-- Week 3-4: Add cost metrics tables
-- Week 5-6: Add anomalies, recommendations

-- Enable extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_stat_statements";

-- ============================================
-- Cost Metrics Table (Week 3-4)
-- ============================================

CREATE TABLE IF NOT EXISTS cost_metrics (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  timestamp TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  provider VARCHAR(10) NOT NULL,  -- 'aws', 'gcp', 'azure'
  service VARCHAR(100) NOT NULL,  -- 'ec2', 'rds', 'compute', etc
  account_id VARCHAR(50),         -- Cloud account ID
  region VARCHAR(50),             -- Cloud region
  cost_usd DECIMAL(12, 4) NOT NULL,
  currency VARCHAR(3) DEFAULT 'USD',
  tags JSONB,                     -- {'env': 'prod', 'team': 'platform', etc}
  metadata JSONB,                 -- Additional data
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

  UNIQUE(timestamp, provider, service, account_id, region)
);

CREATE INDEX idx_cost_metrics_timestamp ON cost_metrics(timestamp DESC);
CREATE INDEX idx_cost_metrics_provider ON cost_metrics(provider);
CREATE INDEX idx_cost_metrics_service ON cost_metrics(service);
CREATE INDEX idx_cost_metrics_tags ON cost_metrics USING GIN(tags);

-- ============================================
-- Anomalies Table (Week 5-6)
-- ============================================

CREATE TABLE IF NOT EXISTS anomalies (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  metric_id UUID REFERENCES cost_metrics(id) ON DELETE CASCADE,
  anomaly_score FLOAT NOT NULL,  -- 0.0 to 1.0
  confidence FLOAT,              -- 0.0 to 1.0
  detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  addressed BOOLEAN DEFAULT FALSE,
  addressed_at TIMESTAMP,
  resolution_notes TEXT,
  metadata JSONB
);

CREATE INDEX idx_anomalies_metric ON anomalies(metric_id);
CREATE INDEX idx_anomalies_detected ON anomalies(detected_at DESC);

-- ============================================
-- Recommendations Table (Week 7-8)
-- ============================================

CREATE TABLE IF NOT EXISTS recommendations (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  anomaly_id UUID REFERENCES anomalies(id) ON DELETE SET NULL,
  title VARCHAR(255) NOT NULL,
  description TEXT,
  recommendation_type VARCHAR(50),  -- 'rightsizing', 'ri', 'compute', etc
  estimated_savings DECIMAL(10, 2),
  estimated_savings_annual DECIMAL(10, 2),
  roi_months FLOAT,
  confidence FLOAT,  -- 0.0 to 1.0
  priority VARCHAR(10),  -- 'low', 'medium', 'high', 'critical'
  status VARCHAR(20) DEFAULT 'pending',  -- 'pending', 'approved', 'implemented', 'rejected'
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  implemented_at TIMESTAMP,
  metadata JSONB
);

CREATE INDEX idx_recommendations_anomaly ON recommendations(anomaly_id);
CREATE INDEX idx_recommendations_priority ON recommendations(priority);
CREATE INDEX idx_recommendations_status ON recommendations(status);

-- ============================================
-- Incidents Table (Week 9-10)
-- ============================================

CREATE TABLE IF NOT EXISTS incidents (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  title VARCHAR(255) NOT NULL,
  description TEXT,
  severity VARCHAR(10),  -- 'low', 'medium', 'high', 'critical'
  status VARCHAR(20) DEFAULT 'open',  -- 'open', 'investigating', 'resolved', 'closed'
  root_cause TEXT,
  resolution TEXT,
  detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  resolved_at TIMESTAMP,
  metadata JSONB
);

CREATE INDEX idx_incidents_severity ON incidents(severity);
CREATE INDEX idx_incidents_status ON incidents(status);
CREATE INDEX idx_incidents_detected ON incidents(detected_at DESC);

-- ============================================
-- Audit Log (Week 13 - Security)
-- ============================================

CREATE TABLE IF NOT EXISTS audit_log (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  user_id VARCHAR(255),
  action VARCHAR(100),
  resource_type VARCHAR(100),
  resource_id UUID,
  changes JSONB,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_audit_log_user ON audit_log(user_id);
CREATE INDEX idx_audit_log_created ON audit_log(created_at DESC);

-- ============================================
-- Configuration Table
-- ============================================

CREATE TABLE IF NOT EXISTS config (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  key VARCHAR(255) UNIQUE NOT NULL,
  value JSONB,
  description TEXT,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO config (key, value, description) VALUES
  ('anomaly_threshold', '0.75', 'Score threshold for anomaly alerts'),
  ('feature_flags', '{"ml_enabled": false, "recommendations_enabled": false}', 'Feature flags for gradual rollout'),
  ('notification_channels', '["email"]', 'Where to send alerts')
ON CONFLICT (key) DO NOTHING;

-- ============================================
-- Views for Common Queries
-- ============================================

-- Daily cost summary
CREATE VIEW IF NOT EXISTS daily_cost_summary AS
SELECT
  DATE(timestamp) AS date,
  provider,
  SUM(cost_usd) AS total_cost,
  COUNT(DISTINCT service) AS service_count,
  COUNT(DISTINCT account_id) AS account_count
FROM cost_metrics
GROUP BY DATE(timestamp), provider
ORDER BY date DESC;

-- Weekly trends
CREATE VIEW IF NOT EXISTS weekly_trends AS
SELECT
  DATE_TRUNC('week', timestamp)::DATE AS week,
  provider,
  service,
  SUM(cost_usd) AS total_cost,
  AVG(cost_usd) AS avg_cost
FROM cost_metrics
GROUP BY DATE_TRUNC('week', timestamp), provider, service
ORDER BY week DESC;

-- ============================================
-- Grants (for multi-user access)
-- ============================================

GRANT USAGE ON SCHEMA public TO PUBLIC;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO PUBLIC;
GRANT SELECT, INSERT, UPDATE ON cost_metrics TO PUBLIC;
GRANT SELECT, INSERT, UPDATE ON anomalies TO PUBLIC;
GRANT SELECT, INSERT, UPDATE ON recommendations TO PUBLIC;
GRANT SELECT, INSERT, UPDATE ON incidents TO PUBLIC;
GRANT SELECT, INSERT ON audit_log TO PUBLIC;

-- ============================================
-- Triggers for Updated At
-- ============================================

CREATE OR REPLACE FUNCTION update_timestamp()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = CURRENT_TIMESTAMP;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_cost_metrics_timestamp
BEFORE UPDATE ON cost_metrics
FOR EACH ROW
EXECUTE FUNCTION update_timestamp();

-- ============================================
-- Comments
-- ============================================

COMMENT ON TABLE cost_metrics IS 'Time-series cost data from cloud providers. Added Week 3-4.';
COMMENT ON TABLE anomalies IS 'Detected cost anomalies from ML models. Added Week 5-6.';
COMMENT ON TABLE recommendations IS 'AI-powered cost optimization recommendations. Added Week 7-8.';
COMMENT ON TABLE incidents IS 'Operational incidents and their resolutions. Added Week 9-10.';

COMMENT ON COLUMN cost_metrics.tags IS 'JSON tags for cost allocation and filtering (env, team, project)';
COMMENT ON COLUMN anomalies.anomaly_score IS 'ML model confidence (0=normal, 1=definitely anomalous)';
COMMENT ON COLUMN recommendations.roi_months IS 'Months to break even on this recommendation';
