/**
 * Cost Dashboard - Main React Component
 * Week 1-2: Basic layout and component structure
 * Week 3-4: Integrate API, fetch real cost data
 * Week 5-6: Add anomaly visualization
 * Week 7-8: Add recommendation cards
 */

import React, { useState, useEffect } from "react";
import {
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";

interface CostData {
  total_cost: number;
  currency: string;
  breakdown: Array<{
    service: string;
    cost: number;
    trend: "up" | "down" | "flat";
  }>;
}

interface Anomaly {
  timestamp: string;
  anomaly_score: number;
  likely_cause: string;
}

export const CostDashboard: React.FC = () => {
  const [costs, setCosts] = useState<CostData | null>(null);
  const [anomalies, setAnomalies] = useState<Anomaly[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchCostData();
  }, []);

  const fetchCostData = async () => {
    try {
      setLoading(true);
      const today = new Date();
      const thirtyDaysAgo = new Date(today.getTime() - 30 * 24 * 60 * 60 * 1000);

      const startDate = thirtyDaysAgo.toISOString().split("T")[0];
      const endDate = today.toISOString().split("T")[0];

      const response = await fetch(
        `/api/v1/costs?start_date=${startDate}&end_date=${endDate}&provider=aws`
      );

      if (!response.ok) {
        throw new Error("Failed to fetch cost data");
      }

      const data = await response.json();
      setCosts(data);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unknown error");
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-screen">
        <div className="text-xl text-gray-600">Loading cost data...</div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex items-center justify-center h-screen">
        <div className="text-xl text-red-600">Error: {error}</div>
      </div>
    );
  }

  if (!costs) {
    return (
      <div className="flex items-center justify-center h-screen">
        <div className="text-xl text-gray-600">No cost data available</div>
      </div>
    );
  }

  return (
    <div className="p-8 bg-gray-50 min-h-screen">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-4xl font-bold text-gray-900">Cost Dashboard</h1>
        <p className="text-gray-600 mt-2">AI-Powered Cloud Cost Analytics</p>
      </div>

      {/* Alert Banner - Week 5-6 */}
      {anomalies.length > 0 && (
        <div className="mb-6 p-4 bg-yellow-50 border-l-4 border-yellow-400 rounded">
          <p className="text-yellow-800 font-semibold">
            ⚠️ {anomalies.length} cost anomalies detected
          </p>
        </div>
      )}

      {/* KPI Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
        <KPICard
          title="Total Cost (30d)"
          value={`$${costs.total_cost.toFixed(2)}`}
          trend="up"
          icon="📊"
        />
        <KPICard
          title="Daily Average"
          value={`$${(costs.total_cost / 30).toFixed(2)}`}
          trend="flat"
          icon="📈"
        />
        <KPICard
          title="Potential Savings"
          value="Coming Q2"
          trend="down"
          icon="💰"
        />
      </div>

      {/* Cost Breakdown Chart */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-8">
        <div className="bg-white p-6 rounded-lg shadow">
          <h2 className="text-xl font-bold text-gray-900 mb-4">
            Cost by Service
          </h2>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={costs.breakdown}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="service" />
              <YAxis />
              <Tooltip formatter={(value) => `$${value.toFixed(2)}`} />
              <Bar dataKey="cost" fill="#3b82f6" />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="bg-white p-6 rounded-lg shadow">
          <h2 className="text-xl font-bold text-gray-900 mb-4">Service List</h2>
          <div className="space-y-3">
            {costs.breakdown.map((item) => (
              <ServiceRow key={item.service} service={item} />
            ))}
          </div>
        </div>
      </div>

      {/* Recommendations - Week 7-8 */}
      <div className="bg-white p-6 rounded-lg shadow">
        <h2 className="text-xl font-bold text-gray-900 mb-4">
          Optimization Recommendations
        </h2>
        <div className="p-4 bg-blue-50 border border-blue-200 rounded">
          <p className="text-blue-800">
            💡 Recommendations will appear here in Week 7-8 after ML models are
            trained
          </p>
        </div>
      </div>
    </div>
  );
};

interface KPICardProps {
  title: string;
  value: string;
  trend: "up" | "down" | "flat";
  icon: string;
}

const KPICard: React.FC<KPICardProps> = ({ title, value, trend, icon }) => {
  const trendColor = {
    up: "text-red-600",
    down: "text-green-600",
    flat: "text-gray-600",
  };

  const trendSymbol = {
    up: "↑",
    down: "↓",
    flat: "→",
  };

  return (
    <div className="bg-white p-6 rounded-lg shadow hover:shadow-lg transition">
      <div className="flex justify-between items-start mb-4">
        <div className="text-3xl">{icon}</div>
        <span className={`text-sm font-semibold ${trendColor[trend]}`}>
          {trendSymbol[trend]}
        </span>
      </div>
      <p className="text-gray-600 text-sm mb-2">{title}</p>
      <p className="text-2xl font-bold text-gray-900">{value}</p>
    </div>
  );
};

interface ServiceRowProps {
  service: {
    service: string;
    cost: number;
    trend: "up" | "down" | "flat";
  };
}

const ServiceRow: React.FC<ServiceRowProps> = ({ service }) => {
  const trendColor = {
    up: "text-red-600 bg-red-50",
    down: "text-green-600 bg-green-50",
    flat: "text-gray-600 bg-gray-50",
  };

  const trendSymbol = {
    up: "↑",
    down: "↓",
    flat: "→",
  };

  return (
    <div className="flex justify-between items-center p-3 border-b border-gray-100">
      <span className="font-medium text-gray-900">{service.service}</span>
      <div className="flex items-center gap-4">
        <span className="text-lg font-bold text-gray-900">
          ${service.cost.toFixed(2)}
        </span>
        <span
          className={`px-3 py-1 rounded-full text-sm font-semibold ${
            trendColor[service.trend]
          }`}
        >
          {trendSymbol[service.trend]}
        </span>
      </div>
    </div>
  );
};

export default CostDashboard;
