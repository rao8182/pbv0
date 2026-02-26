import React, { useState } from "react";
import "@/App.css";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { Toaster } from "@/components/ui/sonner";
import CattleForm from "./components/CattleForm";
import PriceTrendDashboard from "./components/PriceTrendDashboard";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
export const API = `${BACKEND_URL}/api`;

function App() {
  const [cattleData, setCattleData] = useState(null);
  const [priceData, setPriceData] = useState(null);
  const [showResults, setShowResults] = useState(false);

  const handlePrediction = (cattle, price) => {
    setCattleData(cattle);
    setPriceData(price);
    setShowResults(true);
  };

  const handleReset = () => {
    setCattleData(null);
    setPriceData(null);
    setShowResults(false);
  };

  return (
    <div className="min-h-screen bg-background">
      <BrowserRouter>
        <Routes>
          <Route
            path="/"
            element={
              <main className="min-h-screen">
                {!showResults ? (
                  <CattleForm onPrediction={handlePrediction} />
                ) : (
                  <PriceTrendDashboard
                    cattleData={cattleData}
                    priceData={priceData}
                    onReset={handleReset}
                  />
                )}
              </main>
            }
          />
        </Routes>
      </BrowserRouter>
      <Toaster position="top-center" richColors />
    </div>
  );
}

export default App;
