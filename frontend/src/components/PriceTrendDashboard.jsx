import React, { useCallback, useEffect, useMemo, useState } from "react";
import axios from "axios";
import { toast } from "sonner";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import {
  Area,
  AreaChart,
  CartesianGrid,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  ArrowLeft,
  Calendar,
  DollarSign,
  IndianRupee,
  Loader2,
  RefreshCw,
  ShoppingCart,
  Sparkles,
  TrendingUp,
} from "lucide-react";
import { API } from "../App";
import FullLifecycleGraph from "./FullLifecycleGraph";
import ROIIntelligenceLayer from "./ROIIntelligenceLayer";
import ActualInvestmentROI from "./ActualInvestmentROI";
import MonthlyTrendVisualization from "./MonthlyTrendVisualization";

const MONTH_NAMES = {
  Jan: "January",
  Feb: "February",
  Mar: "March",
  Apr: "April",
  May: "May",
  Jun: "June",
  Jul: "July",
  Aug: "August",
  Sep: "September",
  Oct: "October",
  Nov: "November",
  Dec: "December",
};

const TABS = [
  { id: "summary", label: "Seedha Plan" },
  { id: "timeline", label: "Mahina View" },
  { id: "advanced", label: "Advanced" },
];

const formatPrice = (price) => {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(price || 0);
};

const getMonthLabel = (month) => MONTH_NAMES[month] || month || "N/A";
const isMobileViewport = () => (typeof window !== "undefined" ? window.innerWidth < 768 : false);

const PriceTrendDashboard = ({ cattleData, priceData, onReset }) => {
  const [aiInsights, setAiInsights] = useState(null);
  const [insightsLoading, setInsightsLoading] = useState(false);
  const [activeTab, setActiveTab] = useState("summary");
  const [isMobile, setIsMobile] = useState(isMobileViewport);

  const fetchAiInsights = useCallback(async () => {
    setInsightsLoading(true);
    try {
      const response = await axios.post(`${API}/ai-insights`, {
        ...cattleData,
        price_data: priceData,
      });
      setAiInsights(response.data.insights);
    } catch (error) {
      toast.error("AI insights load nahi ho paye");
    } finally {
      setInsightsLoading(false);
    }
  }, [cattleData, priceData]);

  useEffect(() => {
    if (priceData?.explanation_text) {
      setAiInsights(priceData.explanation_text);
      return;
    }
    if (cattleData && priceData) {
      fetchAiInsights();
    }
  }, [cattleData, priceData, fetchAiInsights]);

  useEffect(() => {
    const handleResize = () => setIsMobile(isMobileViewport());
    handleResize();
    window.addEventListener("resize", handleResize);
    return () => window.removeEventListener("resize", handleResize);
  }, []);

  const lifecycleData = priceData.monthly_predictions || priceData.lifecycle_projection || [];
  const chartData =
    lifecycleData.length > 0
      ? lifecycleData.map((item) => ({
          month: item.calendar_month || item.month,
          monthYear: item.month_year || item.calendar_month || item.month,
          price: item.price,
          lactation: item.lactation_stage,
          pregnancy: item.pregnancy_status,
          byaat: item.byaat,
          isDry: item.is_dry_period,
          monthNumber: item.month_number,
          year: item.year,
          isBestBuy: (item.calendar_month || item.month) === priceData.best_buy_month,
          isBestSell: (item.calendar_month || item.month) === priceData.best_sell_month,
        }))
      : Object.entries(priceData.monthly_prices || {}).map(([month, price]) => ({
          month,
          monthYear: month,
          price,
          isBestBuy: month === priceData.best_buy_month,
          isBestSell: month === priceData.best_sell_month,
        }));

  const prices = chartData.map((d) => d.price).filter((p) => Number.isFinite(p) && p > 0);
  const minPrice = prices.length ? Math.min(...prices) : 0;
  const maxPrice = prices.length ? Math.max(...prices) : 0;
  const priceRange = maxPrice - minPrice;
  const rangePadding = priceRange > 0 ? priceRange * 0.15 : Math.max(maxPrice * 0.1, 1000);
  const yMin = prices.length ? Math.max(0, Math.floor((minPrice - rangePadding) / 1000) * 1000) : "auto";
  const yMax = prices.length ? Math.ceil((maxPrice + rangePadding) / 1000) * 1000 : "auto";
  const quickChartInterval = useMemo(() => {
    if (!chartData.length) return 0;
    const maxLabels = isMobile ? 6 : chartData.length;
    return Math.max(Math.ceil(chartData.length / maxLabels) - 1, 0);
  }, [chartData.length, isMobile]);

  const bestBuyPoint = chartData.find((item) => item.isBestBuy);
  const bestSellPoint = chartData.find((item) => item.isBestSell);
  const bestBuyLabel = getMonthLabel(priceData.best_buy_month);
  const bestSellLabel = getMonthLabel(priceData.best_sell_month);
  const potentialReturnPercent =
    priceData.best_buy_price > 0 ? ((priceData.potential_profit / priceData.best_buy_price) * 100).toFixed(1) : "0.0";

  const CustomTooltip = ({ active, payload, label }) => {
    if (!active || !payload || payload.length === 0) {
      return null;
    }

    const data = payload[0].payload;
    const labelText = typeof label === "string" ? label : "";
    const monthPart = data.month || labelText.split("'")[0];
    const monthName = MONTH_NAMES[monthPart] || labelText;

    return (
      <div className="bg-white p-4 rounded-xl shadow-lg border border-border max-w-xs">
        <div className="flex items-center justify-between mb-2">
          <p className="font-semibold text-foreground">
            {monthName}
            {data.year ? ` ${data.year}` : ""}
          </p>
          {data.monthNumber ? <Badge variant="outline">Month {data.monthNumber}</Badge> : null}
        </div>
        <p className="text-2xl font-bold" style={{ fontFamily: "monospace" }}>
          {formatPrice(data.price)}
        </p>
        {data.isBestBuy ? <Badge className="mt-2 bg-secondary text-white">Best Time to Buy</Badge> : null}
        {data.isBestSell ? <Badge className="mt-2 bg-primary text-white">Best Time to Sell</Badge> : null}
      </div>
    );
  };

  const renderSummaryTab = () => (
    <>
      <Card className="card-shadow mb-5 border-l-4 border-l-primary">
        <CardHeader className="pb-3">
          <CardTitle className="text-lg" style={{ fontFamily: "Merriweather, serif" }}>
            Aaj Ka Seedha Plan
          </CardTitle>
          <CardDescription>Is prediction ke basis par aapke liye best action plan.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-3 text-sm">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div className="rounded-lg bg-secondary/10 p-3 border border-secondary/20">
              <p className="text-xs text-muted-foreground mb-1">Buy Window</p>
              <p className="font-semibold text-secondary">{bestBuyLabel}</p>
              <p className="font-mono">{formatPrice(priceData.best_buy_price)}</p>
            </div>
            <div className="rounded-lg bg-primary/10 p-3 border border-primary/20">
              <p className="text-xs text-muted-foreground mb-1">Sell Window</p>
              <p className="font-semibold text-primary">{bestSellLabel}</p>
              <p className="font-mono">{formatPrice(priceData.best_sell_price)}</p>
            </div>
            <div className="rounded-lg bg-accent/20 p-3 border border-accent/40">
              <p className="text-xs text-muted-foreground mb-1">Expected Gain</p>
              <p className="font-semibold text-accent">{formatPrice(priceData.potential_profit)}</p>
              <p className="text-xs text-accent">~{potentialReturnPercent}% return</p>
            </div>
          </div>
          <div className="rounded-lg bg-muted/30 p-3 border text-muted-foreground">
            <p>1. <span className="font-medium text-foreground">{bestBuyLabel}</span> ke aas-paas khareedna generally better rehta hai.</p>
            <p>2. <span className="font-medium text-foreground">{bestSellLabel}</span> tak hold karne se resale chance improve hota hai.</p>
            <p>3. Profit estimate mein local transport aur negotiation include nahi hai.</p>
          </div>
        </CardContent>
      </Card>

      <Card className="card-shadow mb-5">
        <CardHeader className="pb-3">
          <CardTitle className="text-lg" style={{ fontFamily: "Merriweather, serif" }}>
            Aapka Input Snapshot
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
            <div>
              <span className="text-muted-foreground">Type</span>
              <p className="font-medium">{cattleData.pashu_type || "Buffalo"}</p>
            </div>
            <div>
              <span className="text-muted-foreground">Breed</span>
              <p className="font-medium">{cattleData.breed}</p>
            </div>
            <div>
              <span className="text-muted-foreground">Byaat</span>
              <p className="font-medium">{cattleData.byaat}</p>
            </div>
            <div>
              <span className="text-muted-foreground">Milk Capacity</span>
              <p className="font-medium">{cattleData.milk_capacity}</p>
            </div>
          </div>
          <div className="flex flex-wrap gap-2 mt-4 pt-4 border-t">
            {priceData.model_type === "ml" ? (
              <Badge className="bg-secondary/10 text-secondary border-secondary/30">ML Powered</Badge>
            ) : null}
            <Badge variant="outline" className="bg-accent/10 text-accent border-accent/30">
              Pregnancy: {cattleData.pregnancy_status}
            </Badge>
            {priceData.price_volatility_percent ? (
              <Badge variant="outline">Volatility: {priceData.price_volatility_percent}%</Badge>
            ) : null}
            {priceData.expected_appreciation_percent ? (
              <Badge variant="outline">Expected Return: {priceData.expected_appreciation_percent}%</Badge>
            ) : null}
          </div>
        </CardContent>
      </Card>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-5">
        <Card className="card-shadow border-l-4 border-l-secondary">
          <CardContent className="pt-5">
            <p className="text-sm text-muted-foreground">Best Buy Time</p>
            <p className="text-2xl font-bold text-secondary mt-1" style={{ fontFamily: "monospace" }}>
              {formatPrice(priceData.best_buy_price)}
            </p>
            <div className="flex items-center gap-2 mt-2">
              <ShoppingCart className="h-4 w-4 text-secondary" />
              <span className="text-sm font-medium">{bestBuyLabel}</span>
            </div>
          </CardContent>
        </Card>

        <Card className="card-shadow border-l-4 border-l-primary">
          <CardContent className="pt-5">
            <p className="text-sm text-muted-foreground">Best Sell Time</p>
            <p className="text-2xl font-bold text-primary mt-1" style={{ fontFamily: "monospace" }}>
              {formatPrice(priceData.best_sell_price)}
            </p>
            <div className="flex items-center gap-2 mt-2">
              <DollarSign className="h-4 w-4 text-primary" />
              <span className="text-sm font-medium">{bestSellLabel}</span>
            </div>
          </CardContent>
        </Card>

        <Card className="card-shadow bg-gradient-to-br from-accent/10 to-accent/5 border-accent/30">
          <CardContent className="pt-5">
            <p className="text-sm text-muted-foreground">Potential Profit</p>
            <p className="text-2xl font-bold text-accent mt-1" style={{ fontFamily: "monospace" }}>
              {formatPrice(priceData.potential_profit)}
            </p>
            <div className="flex items-center gap-2 mt-2">
              <IndianRupee className="h-4 w-4 text-accent" />
              <span className="text-sm font-medium">+{potentialReturnPercent}% approx</span>
            </div>
          </CardContent>
        </Card>
      </div>

      <Card className="card-shadow mb-5">
        <CardHeader className="pb-3">
          <CardTitle className="text-lg" style={{ fontFamily: "Merriweather, serif" }}>
            Price Trend (Quick Nazariya)
          </CardTitle>
          <CardDescription>Mobile pe clearly dekhne ke liye yeh simplified trend chart hai.</CardDescription>
        </CardHeader>
        <CardContent>
          {chartData.length > 0 ? (
            <div className="h-[22rem] md:h-72" data-testid="quick-trend-chart">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={chartData} margin={{ top: 20, right: 10, left: 0, bottom: 10 }}>
                  <defs>
                    <linearGradient id="quickTrendGradient" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#2F855A" stopOpacity={0.35} />
                      <stop offset="95%" stopColor="#2F855A" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis
                    dataKey="monthYear"
                    tick={{ fill: "#64748B", fontSize: isMobile ? 12 : 11 }}
                    interval={quickChartInterval}
                    minTickGap={isMobile ? 16 : 8}
                  />
                  <YAxis
                    domain={[yMin, yMax]}
                    tickFormatter={(value) => `₹${Math.round(value / 1000)}k`}
                    tick={{ fill: "#64748B", fontSize: isMobile ? 12 : 11 }}
                  />
                  <Tooltip content={<CustomTooltip />} cursor={{ stroke: "#64748B", strokeWidth: 2 }} />
                  {bestBuyPoint ? (
                    <ReferenceLine x={bestBuyPoint.monthYear} stroke="#2F855A" strokeDasharray="4 4" />
                  ) : null}
                  {bestSellPoint ? (
                    <ReferenceLine x={bestSellPoint.monthYear} stroke="#C05621" strokeDasharray="4 4" />
                  ) : null}
                  <Area type="monotone" dataKey="price" stroke="#2F855A" fill="url(#quickTrendGradient)" />
                  <Line
                    type="monotone"
                    dataKey="price"
                    stroke="#1F2937"
                    strokeWidth={2}
                    dot={false}
                    activeDot={{ r: isMobile ? 9 : 7, stroke: "#fff", strokeWidth: 2 }}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="text-sm text-muted-foreground">Trend chart ke liye data available nahi hai.</p>
          )}
        </CardContent>
      </Card>

      <Card className="card-shadow border-l-4 border-l-accent" data-testid="ai-insights-card">
        <CardHeader>
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div className="p-2 bg-accent/20 rounded-full">
                <Sparkles className="h-5 w-5 text-accent" />
              </div>
              <CardTitle style={{ fontFamily: "Merriweather, serif" }}>AI Expert Ki Salah</CardTitle>
            </div>
            {!insightsLoading ? (
              <Button
                variant="ghost"
                size="sm"
                onClick={fetchAiInsights}
                data-testid="refresh-insights-btn"
                className="rounded-full"
              >
                <RefreshCw className="h-4 w-4" />
              </Button>
            ) : null}
          </div>
        </CardHeader>
        <CardContent>
          {insightsLoading ? (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="h-8 w-8 animate-spin text-accent" />
              <span className="ml-3 text-muted-foreground">AI expert soch raha hai...</span>
            </div>
          ) : aiInsights ? (
            <div className="bg-accent/5 rounded-xl p-5 border border-accent/20">
              <p className="text-foreground leading-relaxed whitespace-pre-line" data-testid="ai-insights-text">
                {aiInsights}
              </p>
            </div>
          ) : (
            <div className="text-center py-8 text-muted-foreground">
              <p>AI insights abhi available nahi hain</p>
              <Button
                variant="outline"
                size="sm"
                onClick={fetchAiInsights}
                className="mt-3 rounded-full"
                data-testid="retry-insights-btn"
              >
                Try Again
              </Button>
            </div>
          )}
        </CardContent>
      </Card>
    </>
  );

  const renderTimelineTab = () => (
    <div className="space-y-5">
      <Card className="card-shadow border-l-4 border-l-primary">
        <CardHeader>
          <CardTitle className="text-lg" style={{ fontFamily: "Merriweather, serif" }}>
            Mahina Timeline
          </CardTitle>
          <CardDescription>
            Yahan month-by-month movement dekhein aur apni buying timeline compare karein.
          </CardDescription>
        </CardHeader>
      </Card>

      <MonthlyTrendVisualization
        priceData={priceData}
        roiIntelligence={priceData.roi_intelligence}
        cattleDetails={{
          breed: cattleData.breed,
          byaat: cattleData.byaat,
          milk_capacity: cattleData.milk_capacity,
          lactation_stage: cattleData.lactation_stage,
          pregnancy_status: cattleData.pregnancy_status,
          calf_status: cattleData.calf_status,
        }}
      />
    </div>
  );

  const renderAdvancedTab = () => (
    <div className="space-y-5">
      <Card className="card-shadow border-l-4 border-l-accent">
        <CardHeader>
          <CardTitle className="text-lg" style={{ fontFamily: "Merriweather, serif" }}>
            Advanced Analysis
          </CardTitle>
          <CardDescription>
            Detailed ROI simulation, actual investment calculator, aur full lifecycle graphs.
          </CardDescription>
        </CardHeader>
      </Card>

      {priceData.roi_intelligence ? (
        <ROIIntelligenceLayer
          priceData={priceData}
          roiIntelligence={priceData.roi_intelligence}
          roiExplanation={priceData.roi_explanation}
        />
      ) : (
        <Card className="card-shadow">
          <CardContent className="py-6 text-sm text-muted-foreground">
            ROI intelligence data available nahi hai.
          </CardContent>
        </Card>
      )}

      <ActualInvestmentROI
        cattleDetails={{
          breed: cattleData.breed,
          byaat: cattleData.byaat,
          milk_capacity: cattleData.milk_capacity,
          lactation_stage: cattleData.lactation_stage,
          pregnancy_status: cattleData.pregnancy_status,
          calf_status: cattleData.calf_status,
        }}
      />

      <FullLifecycleGraph cattleData={cattleData} />
    </div>
  );

  return (
    <div className="min-h-screen bg-background py-6 px-4">
      <div className="max-w-5xl mx-auto">
        <div className="flex items-center justify-between mb-5 gap-3">
          <Button variant="ghost" onClick={onReset} data-testid="back-btn" className="rounded-full">
            <ArrowLeft className="h-4 w-4 mr-2" />
            Naya Search
          </Button>
          <div className="flex items-center gap-2 bg-white rounded-full px-4 py-2 shadow-sm">
            <TrendingUp className="h-5 w-5 text-secondary" />
            <span className="text-sm font-medium text-secondary">PashuBazaar Trends</span>
          </div>
        </div>

        <div className="grid grid-cols-3 gap-2 p-1 bg-muted rounded-xl mb-5">
          {TABS.map((tab) => (
            <Button
              key={tab.id}
              type="button"
              variant={activeTab === tab.id ? "default" : "ghost"}
              className="h-10 rounded-lg text-sm"
              onClick={() => setActiveTab(tab.id)}
              data-testid={`results-tab-${tab.id}`}
            >
              {tab.label}
            </Button>
          ))}
        </div>

        {activeTab === "summary" ? renderSummaryTab() : null}
        {activeTab === "timeline" ? renderTimelineTab() : null}
        {activeTab === "advanced" ? renderAdvancedTab() : null}

        <div className="mt-6 text-center text-sm text-muted-foreground">
          <p>Yeh data market research pe based hai. Actual prices local market conditions pe depend karti hain.</p>
        </div>
      </div>
    </div>
  );
};

export default PriceTrendDashboard;
