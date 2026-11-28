/**
 * React App Entry Point
 * Week 1-2: Basic layout
 * Week 3+: Add more pages/features
 */

import React, { Suspense } from "react";
import CostDashboard from "./pages/CostDashboard";
import "./App.css";

const App: React.FC = () => {
  return (
    <div className="min-h-screen bg-gray-50">
      <Suspense fallback={<div>Loading...</div>}>
        <CostDashboard />
      </Suspense>
    </div>
  );
};

export default App;
