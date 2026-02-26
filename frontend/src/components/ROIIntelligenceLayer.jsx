import React, { useState, useMemo, useEffect } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Switch } from "@/components/ui/switch";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Tooltip as UITooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Area,
  ComposedChart,
  ReferenceArea,
  ReferenceLine,
  Bar,
} from "recharts";
import {
  TrendingUp,
  TrendingDown,
  AlertTriangle,
  CheckCircle,
  Target,
  Sparkles,
  Calculator,
  Info,
  ArrowRight,
  DollarSign,
  Milk,
  Shield,
  PiggyBank,
  Activity,
  Zap,
} from "lucide-react";

const formatPrice = (price) => {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(price);
};

// Info Icon with Tooltip Component
const InfoTooltip = ({ content }) => (
  <TooltipProvider>
    <UITooltip>
      <TooltipTrigger asChild>
        <Info className="h-4 w-4 text-muted-foreground cursor-help inline-block ml-1" />
      </TooltipTrigger>
      <TooltipContent className="max-w-xs">
        <p className="text-xs">{content}</p>
      </TooltipContent>
    </UITooltip>
  </TooltipProvider>
);

const isMobileViewport = () => (typeof window !== "undefined" ? window.innerWidth < 768 : false);

const ROIIntelligenceLayer = ({ priceData, roiIntelligence, roiExplanation }) => {
  const [showROILayer, setShowROILayer] = useState(true);
  const [buyMonth, setBuyMonth] = useState(1);
  const [sellMonth, setSellMonth] = useState(12);
  const [showHoldingSimulator, setShowHoldingSimulator] = useState(false);
  const [isMobile, setIsMobile] = useState(isMobileViewport);

  // Extract data safely
  const roiData = useMemo(() => roiIntelligence?.roi_data || [], [roiIntelligence]);
  const highRoiWindows = useMemo(() => roiIntelligence?.high_roi_windows || [], [roiIntelligence]);
  const lowRoiZones = useMemo(() => roiIntelligence?.low_roi_zones || [], [roiIntelligence]);
  const summary = useMemo(() => roiIntelligence?.summary || {}, [roiIntelligence]);
  const operatingParams = useMemo(() => roiIntelligence?.operating_params || {}, [roiIntelligence]);

  useEffect(() => {
    const handleResize = () => setIsMobile(isMobileViewport());
    handleResize();
    window.addEventListener("resize", handleResize);
    return () => window.removeEventListener("resize", handleResize);
  }, []);

  // Prepare chart data with ROI zones
  const chartData = useMemo(() => {
    if (!roiData || roiData.length === 0) return [];
    return roiData.map((item, index) => ({
      ...item,
      index: index,
      month: item.month_year || item.calendar_month,
      capitalROI: item.capital_roi?.capital_roi_percent || 0,
      cashflowROI: item.cashflow_roi?.cashflow_roi_percent || 0,
      riskAdjustedROI: item.risk_adjusted?.risk_adjusted_roi || item.roi_percent || 0,
      combinedROI: item.risk_adjusted?.combined_roi || 0,
    }));
  }, [roiData]);

  // Calculate holding strategy with 3-layer analysis
  const holdingStrategy = useMemo(() => {
    if (!chartData || chartData.length === 0) return null;
    if (buyMonth >= sellMonth || buyMonth < 1 || sellMonth > chartData.length) {
      return null;
    }

    const buyData = chartData[buyMonth - 1];
    const sellData = chartData[sellMonth - 1];

    if (!buyData || !sellData) return null;

    const buyPrice = buyData.current_price;
    const sellPrice = sellData.current_price;
    const holdingMonths = sellMonth - buyMonth;
    
    // Capital ROI
    const capitalGain = sellPrice - buyPrice;
    const capitalROI = (capitalGain / buyPrice) * 100;
    const annualizedCapitalROI = holdingMonths > 0 ? (capitalROI / holdingMonths) * 12 : 0;
    
    // Estimate Cashflow ROI (simplified)
    const peakMilk = operatingParams.peak_daily_milk || 11;
    const milkPrice = operatingParams.milk_price_per_liter || 55;
    const feedCost = operatingParams.feed_cost_per_day || 250;
    const vetCost = operatingParams.vet_maintenance_monthly || 1500;
    
    const avgMilkFactor = 0.75; // Average milk yield factor
    const totalMilkRevenue = peakMilk * avgMilkFactor * milkPrice * holdingMonths * 30;
    const totalOperatingCost = (feedCost * 30 + vetCost) * holdingMonths;
    const netCashflow = totalMilkRevenue - totalOperatingCost;
    const cashflowROI = (netCashflow / buyPrice) * 100;
    
    // Combined & Risk-Adjusted
    const combinedROI = capitalROI + cashflowROI;
    const riskFactor = 0.88; // Average risk factor
    const riskAdjustedROI = combinedROI * riskFactor;

    let rating, color, riskLevel;
    if (riskAdjustedROI > 40) {
      rating = "Excellent";
      color = "text-green-600";
      riskLevel = "Low";
    } else if (riskAdjustedROI > 25) {
      rating = "Good";
      color = "text-lime-600";
      riskLevel = "Medium";
    } else if (riskAdjustedROI > 10) {
      rating = "Fair";
      color = "text-yellow-600";
      riskLevel = "Medium";
    } else if (riskAdjustedROI > 0) {
      rating = "Poor";
      color = "text-orange-600";
      riskLevel = "High";
    } else {
      rating = "Loss";
      color = "text-red-600";
      riskLevel = "High";
    }
    
    // Strategy type
    let strategyType;
    if (capitalROI > 30 && cashflowROI < 10) {
      strategyType = "Short-Term Flip";
    } else if (cashflowROI > 15 && capitalROI < 20) {
      strategyType = "Milk Yield Strategy";
    } else if (capitalROI > 20 && cashflowROI > 10) {
      strategyType = "Balanced Strategy";
    } else {
      strategyType = "Moderate Opportunity";
    }

    return {
      buyMonth: buyData.month,
      buyPrice,
      buyStage: buyData.lactation_stage,
      sellMonth: sellData.month,
      sellPrice,
      sellStage: sellData.lactation_stage,
      holdingMonths,
      // Capital
      capitalGain,
      capitalROI: capitalROI.toFixed(1),
      annualizedCapitalROI: annualizedCapitalROI.toFixed(1),
      // Cashflow
      totalMilkRevenue: Math.round(totalMilkRevenue),
      totalOperatingCost: Math.round(totalOperatingCost),
      netCashflow: Math.round(netCashflow),
      cashflowROI: cashflowROI.toFixed(1),
      // Risk-Adjusted
      combinedROI: combinedROI.toFixed(1),
      riskAdjustedROI: riskAdjustedROI.toFixed(1),
      riskLevel,
      // Strategy
      strategyType,
      rating,
      color,
    };
  }, [buyMonth, sellMonth, chartData, operatingParams]);

  const xAxisInterval = useMemo(() => {
    if (!chartData.length) return 0;
    const maxLabels = isMobile ? 6 : chartData.length;
    return Math.max(Math.ceil(chartData.length / maxLabels) - 1, 0);
  }, [chartData.length, isMobile]);

  // Early return after hooks
  if (!roiIntelligence || !roiIntelligence.roi_data || roiData.length === 0) {
    return null;
  }

  // Custom tooltip for ROI chart
  const CustomTooltip = ({ active, payload }) => {
    if (active && payload && payload.length) {
      const data = payload[0].payload;
      const capitalRoi = data.capital_roi || {};
      const cashflowRoi = data.cashflow_roi || {};
      const riskAdj = data.risk_adjusted || {};
      const strategy = data.strategy || {};
      
      return (
        <div className="bg-white p-4 rounded-xl shadow-lg border border-border max-w-sm">
          <div className="flex items-center justify-between mb-2">
            <p className="font-semibold text-foreground">{data.month}</p>
            <Badge
              className={`text-xs ${
                data.roi_zone === "high"
                  ? "bg-green-100 text-green-800"
                  : data.roi_zone === "moderate"
                  ? "bg-lime-100 text-lime-800"
                  : data.roi_zone === "low"
                  ? "bg-yellow-100 text-yellow-800"
                  : "bg-red-100 text-red-800"
              }`}
            >
              {strategy.type || data.roi_zone?.toUpperCase()}
            </Badge>
          </div>

          <div className="space-y-3">
            {/* Price Info */}
            <div className="pb-2 border-b">
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Current Price:</span>
                <span className="font-bold">{formatPrice(data.current_price)}</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Future Peak:</span>
                <span className="font-bold text-green-600">
                  {formatPrice(data.future_peak_price)}
                </span>
              </div>
            </div>
            
            {/* 3-Layer ROI */}
            <div className="space-y-1">
              <div className="flex justify-between text-sm">
                <span className="text-blue-600 flex items-center gap-1">
                  <TrendingUp className="h-3 w-3" /> Capital ROI:
                </span>
                <span className="font-semibold">{capitalRoi.capital_roi_percent || 0}%</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-green-600 flex items-center gap-1">
                  <Milk className="h-3 w-3" /> Cashflow ROI:
                </span>
                <span className="font-semibold">{cashflowRoi.cashflow_roi_percent || 0}%</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-purple-600 flex items-center gap-1">
                  <Shield className="h-3 w-3" /> Risk-Adj ROI:
                </span>
                <span className="font-bold">{riskAdj.risk_adjusted_roi || data.roi_percent}%</span>
              </div>
            </div>
            
            {/* Risk Info */}
            <div className="pt-2 border-t">
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Risk Level:</span>
                <span
                  className={`font-medium ${
                    data.risk_level === "Low"
                      ? "text-green-600"
                      : data.risk_level === "Medium"
                      ? "text-yellow-600"
                      : "text-red-600"
                  }`}
                >
                  {data.risk_level}
                </span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Months to Peak:</span>
                <span className="font-medium">{data.months_to_peak}</span>
              </div>
            </div>
          </div>

          <div className="mt-3 pt-3 border-t border-border/50">
            <p className="text-xs text-muted-foreground">{data.lactation_stage}</p>
            {data.biological_factors?.length > 0 && (
              <div className="mt-1 flex flex-wrap gap-1">
                {data.biological_factors.slice(0, 2).map((factor, i) => (
                  <Badge key={i} variant="outline" className="text-xs">
                    {factor}
                  </Badge>
                ))}
              </div>
            )}
          </div>
        </div>
      );
    }
    return null;
  };

  return (
    <Card className="card-shadow mb-6" data-testid="roi-intelligence-card">
      <CardHeader>
        <div className="flex items-center justify-between flex-wrap gap-4">
          <div>
            <CardTitle
              className="flex items-center gap-2"
              style={{ fontFamily: "Merriweather, serif" }}
            >
              <Target className="h-6 w-6 text-primary" />
              3-Layer ROI Samajh
            </CardTitle>
            <p className="text-sm text-muted-foreground mt-1">
              Seedha breakdown: Capital + Cashflow + Risk-Adjusted ROI
            </p>
          </div>
          <div className="flex items-center gap-2">
            <Switch
              id="roi-layer"
              checked={showROILayer}
              onCheckedChange={setShowROILayer}
            />
            <Label htmlFor="roi-layer" className="text-sm">
              Charts Dikhao
            </Label>
          </div>
        </div>
      </CardHeader>

      <CardContent className="space-y-6">
        {/* 3-Layer ROI Summary Panel */}
        <div className="bg-gradient-to-r from-slate-50 to-slate-100 rounded-xl p-4 border">
          <h3 className="text-sm font-semibold text-slate-700 mb-3 flex items-center gap-2">
            <Activity className="h-4 w-4" />
            ROI Snapshot
          </h3>
          <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
            {/* Capital ROI */}
            <div className="bg-blue-50 rounded-lg p-3 border border-blue-200">
              <div className="flex items-center justify-between">
                <p className="text-xs text-blue-700 font-medium flex items-center gap-1">
                  <TrendingUp className="h-3 w-3" />
                  Capital ROI
                </p>
                <InfoTooltip content="Price appreciation only - excludes milk income and costs" />
              </div>
              <p className="text-2xl font-bold text-blue-800 mt-1">
                {summary.capital_roi || 0}%
              </p>
            </div>
            
            {/* Cashflow ROI */}
            <div className="bg-green-50 rounded-lg p-3 border border-green-200">
              <div className="flex items-center justify-between">
                <p className="text-xs text-green-700 font-medium flex items-center gap-1">
                  <Milk className="h-3 w-3" />
                  Cashflow ROI
                </p>
                <InfoTooltip content="Net milk revenue minus operating costs (feed, vet, maintenance)" />
              </div>
              <p className="text-2xl font-bold text-green-800 mt-1">
                {summary.cashflow_roi || 0}%
              </p>
            </div>
            
            {/* Combined ROI */}
            <div className="bg-purple-50 rounded-lg p-3 border border-purple-200">
              <div className="flex items-center justify-between">
                <p className="text-xs text-purple-700 font-medium flex items-center gap-1">
                  <PiggyBank className="h-3 w-3" />
                  Combined ROI
                </p>
                <InfoTooltip content="Capital ROI + Cashflow ROI before risk adjustment" />
              </div>
              <p className="text-2xl font-bold text-purple-800 mt-1">
                {summary.combined_roi || 0}%
              </p>
            </div>
            
            {/* Risk-Adjusted ROI */}
            <div className="bg-orange-50 rounded-lg p-3 border border-orange-200">
              <div className="flex items-center justify-between">
                <p className="text-xs text-orange-700 font-medium flex items-center gap-1">
                  <Shield className="h-3 w-3" />
                  Risk-Adj ROI
                </p>
                <InfoTooltip content="Combined ROI adjusted for conception, health, seasonality, and aging risks" />
              </div>
              <p className="text-2xl font-bold text-orange-800 mt-1">
                {summary.risk_adjusted_roi || 0}%
              </p>
            </div>
            
            {/* Risk Level */}
            <div
              className={`rounded-lg p-3 border ${
                summary.overall_risk === "Low"
                  ? "bg-emerald-50 border-emerald-200"
                  : summary.overall_risk === "Medium"
                  ? "bg-yellow-50 border-yellow-200"
                  : "bg-red-50 border-red-200"
              }`}
            >
              <div className="flex items-center justify-between">
                <p
                  className={`text-xs font-medium flex items-center gap-1 ${
                    summary.overall_risk === "Low"
                      ? "text-emerald-700"
                      : summary.overall_risk === "Medium"
                      ? "text-yellow-700"
                      : "text-red-700"
                  }`}
                >
                  <AlertTriangle className="h-3 w-3" />
                  Risk Level
                </p>
                <InfoTooltip content="Based on conception probability, milk volatility, seasonality, aging, and health factors" />
              </div>
              <p
                className={`text-2xl font-bold mt-1 ${
                  summary.overall_risk === "Low"
                    ? "text-emerald-800"
                    : summary.overall_risk === "Medium"
                    ? "text-yellow-800"
                    : "text-red-800"
                }`}
              >
                {summary.overall_risk}
              </p>
            </div>
          </div>
        </div>

        {/* Operating Parameters Display */}
        <div className="bg-slate-50 rounded-lg p-3 border text-xs">
          <p className="font-medium text-slate-600 mb-1">Assumptions:</p>
          <div className="flex flex-wrap gap-4 text-slate-500">
            <span>Milk Price: ₹{operatingParams.milk_price_per_liter || 55}/L</span>
            <span>Feed Cost: ₹{operatingParams.feed_cost_per_day || 250}/day</span>
            <span>Vet/Maint: ₹{operatingParams.vet_maintenance_monthly || 1500}/month</span>
            <span>Peak Milk: {operatingParams.peak_daily_milk || 11}L/day</span>
          </div>
        </div>

        {/* ROI Chart with 3 Layers */}
        {showROILayer && (
          <div className="h-[22rem] md:h-80" data-testid="roi-chart">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={chartData} margin={{ top: 20, right: 30, left: 20, bottom: 20 }}>
                <defs>
                  <linearGradient id="capitalGradient" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#3B82F6" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#3B82F6" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="cashflowGradient" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#10B981" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#10B981" stopOpacity={0} />
                  </linearGradient>
                </defs>

                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />

                {/* High ROI Window Highlight */}
                {highRoiWindows.map((window, i) => (
                  <ReferenceArea
                    key={i}
                    x1={window.start_month}
                    x2={window.end_month}
                    fill="#10B981"
                    fillOpacity={0.15}
                    stroke="#10B981"
                    strokeDasharray="3 3"
                  />
                ))}

                {/* Low ROI Warning Zones */}
                {lowRoiZones.map((zone, i) => (
                  <ReferenceLine
                    key={`low-${i}`}
                    x={zone.month_year}
                    stroke="#EF4444"
                    strokeWidth={2}
                    strokeDasharray="5 5"
                    label={{
                      value: "⚠️",
                      position: "top",
                      fontSize: 14,
                    }}
                  />
                ))}

                <XAxis
                  dataKey="month"
                  tick={{ fill: "#64748B", fontSize: isMobile ? 12 : 11 }}
                  axisLine={{ stroke: "#CBD5E0" }}
                  interval={xAxisInterval}
                  minTickGap={isMobile ? 16 : 8}
                />
                <YAxis
                  yAxisId="price"
                  orientation="left"
                  tickFormatter={(value) => `₹${(value / 1000).toFixed(0)}K`}
                  tick={{ fill: "#64748B", fontSize: isMobile ? 12 : 11 }}
                  label={{
                    value: "Price",
                    angle: -90,
                    position: "insideLeft",
                    fill: "#64748B",
                    fontSize: 11,
                  }}
                />
                <YAxis
                  yAxisId="roi"
                  orientation="right"
                  tickFormatter={(value) => `${value}%`}
                  tick={{ fill: "#10B981", fontSize: isMobile ? 12 : 11 }}
                  label={{
                    value: "ROI %",
                    angle: 90,
                    position: "insideRight",
                    fill: "#10B981",
                    fontSize: 11,
                  }}
                />

                <Tooltip content={<CustomTooltip />} cursor={{ stroke: "#64748B", strokeWidth: 2 }} />

                {/* Price Line */}
                <Line
                  yAxisId="price"
                  type="monotone"
                  dataKey="current_price"
                  stroke="#2F855A"
                  strokeWidth={3}
                  dot={{ fill: "#2F855A", r: isMobile ? 5 : 4 }}
                  activeDot={{ r: isMobile ? 9 : 7 }}
                  name="Price"
                />

                {/* Capital ROI Area */}
                <Area
                  yAxisId="roi"
                  type="monotone"
                  dataKey="capitalROI"
                  stroke="#3B82F6"
                  strokeWidth={2}
                  fill="url(#capitalGradient)"
                  name="Capital ROI"
                />
                
                {/* Risk-Adjusted ROI Line */}
                <Line
                  yAxisId="roi"
                  type="monotone"
                  dataKey="riskAdjustedROI"
                  stroke="#F59E0B"
                  strokeWidth={2}
                  strokeDasharray="5 5"
                  dot={false}
                  name="Risk-Adj ROI"
                />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        )}

        {/* ROI Legend */}
        <div className="flex flex-wrap justify-center gap-4 text-sm">
          <div className="flex items-center gap-2">
            <div className="w-4 h-4 rounded bg-green-500" />
            <span>High ROI (&gt;40%)</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-4 h-4 rounded bg-lime-500" />
            <span>Moderate (20-40%)</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-4 h-4 rounded bg-yellow-500" />
            <span>Low (5-20%)</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-4 h-4 rounded bg-red-500" />
            <span>Very Low (&lt;5%)</span>
          </div>
        </div>

        {/* Strategy Classification Cards */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <div className="bg-blue-50 rounded-lg p-3 border border-blue-200 text-center">
            <Zap className="h-5 w-5 text-blue-600 mx-auto mb-1" />
            <p className="text-xs font-semibold text-blue-800">Short-Term Flip</p>
            <p className="text-xs text-blue-600">High capital, low cashflow</p>
          </div>
          <div className="bg-green-50 rounded-lg p-3 border border-green-200 text-center">
            <Milk className="h-5 w-5 text-green-600 mx-auto mb-1" />
            <p className="text-xs font-semibold text-green-800">Milk Yield Strategy</p>
            <p className="text-xs text-green-600">High cashflow, moderate capital</p>
          </div>
          <div className="bg-purple-50 rounded-lg p-3 border border-purple-200 text-center">
            <PiggyBank className="h-5 w-5 text-purple-600 mx-auto mb-1" />
            <p className="text-xs font-semibold text-purple-800">Balanced Strategy</p>
            <p className="text-xs text-purple-600">Good capital + cashflow</p>
          </div>
          <div className="bg-slate-50 rounded-lg p-3 border border-slate-200 text-center">
            <AlertTriangle className="h-5 w-5 text-slate-600 mx-auto mb-1" />
            <p className="text-xs font-semibold text-slate-800">High Risk/Low Reward</p>
            <p className="text-xs text-slate-600">Ho sake to avoid karein</p>
          </div>
        </div>

        {/* High ROI Entry Windows */}
        {highRoiWindows.length > 0 && (
          <div className="bg-green-50 rounded-xl p-4 border border-green-200">
            <div className="flex items-center gap-2 mb-3">
              <CheckCircle className="h-5 w-5 text-green-600" />
              <h4 className="font-semibold text-green-800">High ROI Entry Windows</h4>
            </div>
            <div className="flex flex-wrap gap-3">
              {highRoiWindows.map((window, i) => (
                <div
                  key={i}
                  className="bg-white rounded-lg p-3 border border-green-300 flex items-center gap-3"
                >
                  <div className="text-green-600">
                    <ArrowRight className="h-5 w-5" />
                  </div>
                  <div>
                    <p className="font-semibold text-green-800">
                      {window.start_month} – {window.end_month}
                    </p>
                    <p className="text-sm text-green-600">
                      ROI: {Math.round(window.roi_range[0])}–{Math.round(window.roi_range[1])}%
                    </p>
                    {window.strategy_type && (
                      <Badge variant="outline" className="mt-1 text-xs">
                        {window.strategy_type}
                      </Badge>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Low ROI Warning Zones */}
        {lowRoiZones.length > 0 && (
          <div className="bg-red-50 rounded-xl p-4 border border-red-200">
            <div className="flex items-center gap-2 mb-3">
              <AlertTriangle className="h-5 w-5 text-red-600" />
              <h4 className="font-semibold text-red-800">Low ROI Warning Zones</h4>
            </div>
            <div className="flex flex-wrap gap-3">
              {lowRoiZones.map((zone, i) => (
                <Badge key={i} variant="outline" className="bg-white border-red-300 text-red-700">
                  ⚠️ {zone.month_year}: {zone.reason}
                </Badge>
              ))}
            </div>
          </div>
        )}

        {/* Holding Strategy Simulator - Enhanced */}
        <Card className="border-2 border-dashed border-accent/30">
          <CardHeader className="pb-2">
            <div className="flex items-center justify-between">
              <CardTitle className="text-lg flex items-center gap-2">
                <Calculator className="h-5 w-5 text-accent" />
                Holding Strategy Simulator
              </CardTitle>
              <Button
                variant="outline"
                size="sm"
                onClick={() => setShowHoldingSimulator(!showHoldingSimulator)}
                data-testid="toggle-holding-simulator"
              >
                {showHoldingSimulator ? "Hide" : "Show"}
              </Button>
            </div>
          </CardHeader>

          {showHoldingSimulator && (
            <CardContent className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label className="text-sm mb-2 block">Buy Mahina</Label>
                  <Select
                    value={String(buyMonth)}
                    onValueChange={(v) => setBuyMonth(Number(v))}
                  >
                    <SelectTrigger data-testid="buy-month-select">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {chartData.map((item, i) => (
                        <SelectItem key={i} value={String(i + 1)}>
                          {item.month} ({formatPrice(item.current_price)})
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <div>
                  <Label className="text-sm mb-2 block">Sell Mahina</Label>
                  <Select
                    value={String(sellMonth)}
                    onValueChange={(v) => setSellMonth(Number(v))}
                  >
                    <SelectTrigger data-testid="sell-month-select">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {chartData.map((item, i) => (
                        <SelectItem key={i} value={String(i + 1)}>
                          {item.month} ({formatPrice(item.current_price)})
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              </div>

              {holdingStrategy && (
                <div className="space-y-4">
                  {/* 3-Layer ROI Display */}
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                    <div className="bg-blue-50 rounded-lg p-3 border border-blue-200">
                      <p className="text-xs text-blue-700 font-medium">Capital ROI</p>
                      <p className="text-xl font-bold text-blue-800">{holdingStrategy.capitalROI}%</p>
                      <p className="text-xs text-blue-600">{formatPrice(holdingStrategy.capitalGain)} gain</p>
                    </div>
                    <div className="bg-green-50 rounded-lg p-3 border border-green-200">
                      <p className="text-xs text-green-700 font-medium">Cashflow ROI</p>
                      <p className="text-xl font-bold text-green-800">{holdingStrategy.cashflowROI}%</p>
                      <p className="text-xs text-green-600">{formatPrice(holdingStrategy.netCashflow)} net</p>
                    </div>
                    <div className="bg-purple-50 rounded-lg p-3 border border-purple-200">
                      <p className="text-xs text-purple-700 font-medium">Combined ROI</p>
                      <p className="text-xl font-bold text-purple-800">{holdingStrategy.combinedROI}%</p>
                    </div>
                    <div className="bg-orange-50 rounded-lg p-3 border border-orange-200">
                      <p className="text-xs text-orange-700 font-medium">Risk-Adj ROI</p>
                      <p className="text-xl font-bold text-orange-800">{holdingStrategy.riskAdjustedROI}%</p>
                      <p className="text-xs text-orange-600">Risk: {holdingStrategy.riskLevel}</p>
                    </div>
                  </div>
                  
                  {/* Details */}
                  <div className="bg-slate-50 rounded-lg p-4 border">
                    <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                      <div>
                        <p className="text-muted-foreground">Investment</p>
                        <p className="font-bold">{formatPrice(holdingStrategy.buyPrice)}</p>
                        <p className="text-xs text-muted-foreground">{holdingStrategy.buyMonth}</p>
                      </div>
                      <div>
                        <p className="text-muted-foreground">Sell Value</p>
                        <p className="font-bold">{formatPrice(holdingStrategy.sellPrice)}</p>
                        <p className="text-xs text-muted-foreground">{holdingStrategy.sellMonth}</p>
                      </div>
                      <div>
                        <p className="text-muted-foreground">Milk Revenue</p>
                        <p className="font-bold text-green-600">+{formatPrice(holdingStrategy.totalMilkRevenue)}</p>
                      </div>
                      <div>
                        <p className="text-muted-foreground">Operating Cost</p>
                        <p className="font-bold text-red-600">-{formatPrice(holdingStrategy.totalOperatingCost)}</p>
                      </div>
                    </div>
                  </div>

                  {/* Strategy Rating */}
                  <div
                    className={`rounded-lg p-4 ${
                      holdingStrategy.rating === "Excellent" || holdingStrategy.rating === "Good"
                        ? "bg-green-100 border border-green-300"
                        : holdingStrategy.rating === "Fair"
                        ? "bg-yellow-100 border border-yellow-300"
                        : "bg-red-100 border border-red-300"
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        {holdingStrategy.rating === "Excellent" ||
                        holdingStrategy.rating === "Good" ? (
                          <CheckCircle className="h-5 w-5 text-green-600" />
                        ) : holdingStrategy.rating === "Fair" ? (
                          <Info className="h-5 w-5 text-yellow-600" />
                        ) : (
                          <AlertTriangle className="h-5 w-5 text-red-600" />
                        )}
                        <span className={`font-semibold ${holdingStrategy.color}`}>
                          {holdingStrategy.rating} - {holdingStrategy.strategyType}
                        </span>
                      </div>
                      <Badge variant="outline">
                        {holdingStrategy.holdingMonths} months hold
                      </Badge>
                    </div>
                    <p className="text-sm mt-2 text-muted-foreground">
                      Buy at {holdingStrategy.buyStage?.split(" ")[0]} → Sell at{" "}
                      {holdingStrategy.sellStage?.split(" ")[0]} | 
                      Annualized Capital ROI: {holdingStrategy.annualizedCapitalROI}%
                    </p>
                  </div>
                </div>
              )}
            </CardContent>
          )}
        </Card>

        {/* Transparency Layer */}
        <div className="bg-slate-100 rounded-lg p-4 border text-xs text-slate-600">
          <p className="font-medium text-slate-700 mb-1 flex items-center gap-1">
            <Info className="h-3 w-3" />
            Model Transparency
          </p>
          <p>
            Is ROI model mein milk revenue, feed cost, pregnancy chance, seasonality,
            aur biological aging adjustment include hote hain. Result estimate hota hai,
            actual return local market, animal health, aur management par depend karta hai.
          </p>
        </div>

        {/* AI ROI Explanation */}
        {roiExplanation && (
          <Card className="border-l-4 border-l-accent">
            <CardHeader className="pb-2">
              <div className="flex items-center gap-2">
                <div className="p-2 bg-accent/20 rounded-full">
                  <Sparkles className="h-5 w-5 text-accent" />
                </div>
                <CardTitle className="text-lg">AI Expert Ki Salah - 3-Layer ROI</CardTitle>
              </div>
            </CardHeader>
            <CardContent>
              <div className="bg-accent/5 rounded-xl p-5 border border-accent/20">
                <p
                  className="text-foreground leading-relaxed whitespace-pre-line text-sm"
                  data-testid="roi-ai-text"
                >
                  {roiExplanation}
                </p>
              </div>
            </CardContent>
          </Card>
        )}
      </CardContent>
    </Card>
  );
};

export default ROIIntelligenceLayer;
