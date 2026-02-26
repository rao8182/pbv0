import React, { useState, useEffect, useCallback } from "react";
import axios from "axios";
import { toast } from "sonner";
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
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
  ReferenceArea,
  Legend,
  Area,
  ComposedChart,
} from "recharts";
import {
  Baby,
  Heart,
  Milk,
  TrendingUp,
  TrendingDown,
  Sparkles,
  Activity,
  Calendar,
  Info,
  ToggleLeft,
  ToggleRight,
  RefreshCw,
  Loader2,
} from "lucide-react";
import { API } from "../App";

const formatPrice = (price) => {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(price);
};

const isMobileViewport = () => (typeof window !== "undefined" ? window.innerWidth < 768 : false);

const FullLifecycleGraph = ({ cattleData }) => {
  const [lifecycleData, setLifecycleData] = useState(null);
  const [comparisonData, setComparisonData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [viewMode, setViewMode] = useState("single"); // 'single' or 'comparison'
  const [includeGrowth, setIncludeGrowth] = useState(true);
  const [seasonalOverlay, setSeasonalOverlay] = useState(true);
  const [maxByaats, setMaxByaats] = useState(4);
  const [isMobile, setIsMobile] = useState(isMobileViewport);

  const fetchLifecycleData = useCallback(async () => {
    setLoading(true);
    try {
      const response = await axios.post(`${API}/full-lifecycle`, {
        breed: cattleData?.breed || "Murrah",
        milk_capacity: cattleData?.milk_capacity || "10-12L",
        max_byaats: maxByaats,
        include_growth_phase: includeGrowth,
        seasonal_overlay: seasonalOverlay,
        calf_gender: cattleData?.calf_status || "No Calf",
        view_mode: viewMode,
      });

      if (viewMode === "comparison") {
        setComparisonData(response.data);
        setLifecycleData(null);
      } else {
        setLifecycleData(response.data);
        setComparisonData(null);
      }
    } catch (error) {
      console.error("Lifecycle data error:", error);
      toast.error("Lifecycle data load nahi ho paya");
    } finally {
      setLoading(false);
    }
  }, [cattleData, includeGrowth, maxByaats, seasonalOverlay, viewMode]);

  useEffect(() => {
    fetchLifecycleData();
  }, [fetchLifecycleData]);

  useEffect(() => {
    const handleResize = () => setIsMobile(isMobileViewport());
    handleResize();
    window.addEventListener("resize", handleResize);
    return () => window.removeEventListener("resize", handleResize);
  }, []);

  // Custom tooltip for the lifecycle graph
  const CustomTooltip = ({ active, payload, label }) => {
    if (active && payload && payload.length) {
      const data = payload[0].payload;
      return (
        <div className="bg-white p-4 rounded-xl shadow-lg border border-border max-w-sm">
          <div className="flex items-center justify-between mb-2">
            <p className="font-semibold text-foreground">
              Age: {data.age_months} months ({(data.age_months / 12).toFixed(1)} years)
            </p>
            {data.byaat > 0 && (
              <Badge
                className={`text-xs ${
                  data.byaat === 1
                    ? "bg-blue-100 text-blue-800"
                    : data.byaat === 2
                    ? "bg-green-100 text-green-800"
                    : data.byaat === 3
                    ? "bg-yellow-100 text-yellow-800"
                    : "bg-red-100 text-red-800"
                }`}
              >
                {data.byaat}
                {data.byaat === 1 ? "st" : data.byaat === 2 ? "nd" : data.byaat === 3 ? "rd" : "th"}{" "}
                Byaat
              </Badge>
            )}
          </div>

          <p className="text-2xl font-bold mt-1" style={{ fontFamily: "monospace" }}>
            {formatPrice(data.price)}
          </p>

          <div className="mt-3 pt-3 border-t border-border/50 space-y-2 text-xs">
            <div className="flex items-center gap-2">
              <Activity className="h-3 w-3 text-primary" />
              <span className="text-muted-foreground">Phase: {data.phase}</span>
            </div>
            <div className="flex items-center gap-2">
              <Milk className="h-3 w-3 text-secondary" />
              <span className="text-muted-foreground">{data.stage}</span>
            </div>
            {data.is_pregnant && (
              <div className="flex items-center gap-2">
                <Heart className="h-3 w-3 text-pink-500" />
                <span className="text-muted-foreground">
                  Pregnant ({data.months_pregnant} months)
                </span>
              </div>
            )}
            {data.is_lactating && (
              <div className="flex items-center gap-2">
                <Milk className="h-3 w-3 text-blue-500" />
                <span className="text-muted-foreground">
                  Lactating (Day {data.lactation_day})
                </span>
              </div>
            )}
            {data.is_dry && (
              <Badge className="bg-orange-100 text-orange-700 text-xs">Dry Period</Badge>
            )}

            <div className="pt-2 border-t border-border/30 space-y-1">
              <p className="text-muted-foreground">
                Value Factor: {(data.value_factor * 100).toFixed(0)}%
              </p>
              {data.byaat_multiplier && (
                <p className="text-muted-foreground">
                  Byaat Multiplier: {(data.byaat_multiplier * 100).toFixed(0)}%
                </p>
              )}
              {data.pregnancy_premium > 0 && (
                <p className="text-green-600">
                  Pregnancy Premium: +{formatPrice(data.pregnancy_premium)}
                </p>
              )}
            </div>
          </div>
        </div>
      );
    }
    return null;
  };

  // Get event markers for the graph
  const getEventMarkers = (events) => {
    if (!events) return [];
    return events.filter((e) => ["calving", "puberty", "birth"].includes(e.type));
  };

  // Render single animal lifecycle
  const renderSingleLifecycle = () => {
    if (!lifecycleData) return null;

    const { lifecycle_data, events, insights, ai_explanation } = lifecycleData;
    const eventMarkers = getEventMarkers(events);

    // Find byaat boundaries for reference areas
    const byaatBoundaries = [];
    let currentByaat = 0;
    let startAge = 0;
    
    lifecycle_data.forEach((d, i) => {
      if (d.byaat !== currentByaat) {
        if (currentByaat > 0) {
          byaatBoundaries.push({
            byaat: currentByaat,
            start: startAge,
            end: d.age_months - 1,
          });
        }
        currentByaat = d.byaat;
        startAge = d.age_months;
      }
    });
    if (currentByaat > 0) {
      byaatBoundaries.push({
        byaat: currentByaat,
        start: startAge,
        end: lifecycle_data[lifecycle_data.length - 1].age_months,
      });
    }

    const byaatColors = {
      1: "#3B82F6",
      2: "#10B981",
      3: "#F59E0B",
      4: "#EF4444",
    };

    return (
      <div className="space-y-6">
        {/* Main Lifecycle Graph */}
        <div className="h-[24rem] md:h-96" data-testid="full-lifecycle-chart">
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart data={lifecycle_data} margin={{ top: 20, right: 30, left: 20, bottom: 20 }}>
              <defs>
                <linearGradient id="priceGradient" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#2F855A" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#2F855A" stopOpacity={0} />
                </linearGradient>
              </defs>

              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />

              {/* Byaat reference areas */}
              {byaatBoundaries.map((b) => (
                <ReferenceArea
                  key={b.byaat}
                  x1={b.start}
                  x2={b.end}
                  fill={byaatColors[b.byaat] || "#6B7280"}
                  fillOpacity={0.1}
                  label={{
                    value: `${b.byaat}${b.byaat === 1 ? "st" : b.byaat === 2 ? "nd" : b.byaat === 3 ? "rd" : "th"}`,
                    position: "insideTopRight",
                    fill: byaatColors[b.byaat] || "#6B7280",
                    fontSize: 10,
                  }}
                />
              ))}

              <XAxis
                dataKey="age_months"
                tick={{ fill: "#64748B", fontSize: isMobile ? 12 : 11 }}
                label={{
                  value: "Age (Months)",
                  position: "bottom",
                  offset: 0,
                  fill: "#64748B",
                  fontSize: 12,
                }}
                tickFormatter={(val) => {
                  const yearStep = isMobile ? 24 : 12;
                  return val % yearStep === 0 ? `${val / 12}y` : "";
                }}
              />
              <YAxis
                tickFormatter={(value) => `₹${(value / 1000).toFixed(0)}K`}
                tick={{ fill: "#64748B", fontSize: isMobile ? 12 : 11 }}
                label={{
                  value: "Price (₹)",
                  angle: -90,
                  position: "insideLeft",
                  fill: "#64748B",
                  fontSize: 12,
                }}
              />

              <Tooltip content={<CustomTooltip />} cursor={{ stroke: "#64748B", strokeWidth: 2 }} />

              {/* Event markers as reference lines */}
              {eventMarkers.map((event, i) => (
                <ReferenceLine
                  key={i}
                  x={event.age_months}
                  stroke={
                    event.type === "calving"
                      ? "#10B981"
                      : event.type === "puberty"
                      ? "#8B5CF6"
                      : "#3B82F6"
                  }
                  strokeDasharray="5 5"
                  strokeWidth={2}
                  label={
                    isMobile
                      ? undefined
                      : {
                          value: event.label,
                          position: "top",
                          fill:
                            event.type === "calving"
                              ? "#10B981"
                              : event.type === "puberty"
                              ? "#8B5CF6"
                              : "#3B82F6",
                          fontSize: 9,
                        }
                  }
                />
              ))}

              <Area
                type="monotone"
                dataKey="price"
                stroke="#2F855A"
                strokeWidth={2}
                fill="url(#priceGradient)"
                dot={false}
              />

              <Line
                type="monotone"
                dataKey="price"
                stroke="#2F855A"
                strokeWidth={3}
                dot={(props) => {
                  const { cx, cy, payload } = props;
                  // Show dots only at calving events
                  const isCalving = eventMarkers.some(
                    (e) => e.type === "calving" && e.age_months === payload.age_months
                  );
                  if (isCalving) {
                    return (
                      <circle
                        key={`calving-${payload.age_months}`}
                        cx={cx}
                        cy={cy}
                        r={isMobile ? 10 : 8}
                        fill={byaatColors[payload.byaat] || "#10B981"}
                        stroke="#fff"
                        strokeWidth={2}
                      />
                    );
                  }
                  return null;
                }}
              />
            </ComposedChart>
          </ResponsiveContainer>
        </div>

        {/* Legend */}
        <div className="flex flex-wrap justify-center gap-4 text-sm">
          <div className="flex items-center gap-2">
            <div className="w-4 h-4 rounded-full bg-blue-500" />
            <span>1st Byaat</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-4 h-4 rounded-full bg-green-500" />
            <span>2nd Byaat (+8%)</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-4 h-4 rounded-full bg-yellow-500" />
            <span>3rd Byaat (+12%)</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-4 h-4 rounded-full bg-red-500" />
            <span>4th Byaat (+10%)</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-4 h-1 border-t-2 border-dashed border-purple-500" />
            <span>Breeding Maturity</span>
          </div>
        </div>

        {/* Insights Panel */}
        <Card className="bg-gradient-to-br from-accent/10 to-accent/5 border-accent/20">
          <CardHeader className="pb-2">
            <CardTitle className="text-lg flex items-center gap-2">
              <Info className="h-5 w-5 text-accent" />
              Lifecycle Insights (Seedha Samajh)
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <div>
                <p className="text-sm text-muted-foreground">Highest Lifetime Price</p>
                <p className="text-xl font-bold text-primary" style={{ fontFamily: "monospace" }}>
                  {formatPrice(insights.highest_lifetime_price)}
                </p>
                <p className="text-xs text-muted-foreground">
                  At age {insights.highest_lifetime_age} months
                </p>
              </div>
              <div>
                <p className="text-sm text-muted-foreground">Most Profitable Byaat</p>
                <p className="text-xl font-bold text-secondary">
                  {insights.most_profitable_byaat}
                  {insights.most_profitable_byaat === 1
                    ? "st"
                    : insights.most_profitable_byaat === 2
                    ? "nd"
                    : insights.most_profitable_byaat === 3
                    ? "rd"
                    : "th"}
                </p>
                <p className="text-xs text-muted-foreground">
                  Peak: {formatPrice(insights.most_profitable_peak)}
                </p>
              </div>
              <div>
                <p className="text-sm text-muted-foreground">Lowest Price</p>
                <p className="text-xl font-bold text-orange-600" style={{ fontFamily: "monospace" }}>
                  {formatPrice(insights.lowest_lifetime_price)}
                </p>
                <p className="text-xs text-muted-foreground">At birth/early growth</p>
              </div>
              <div>
                <p className="text-sm text-muted-foreground">Diminishing Returns</p>
                <p className="text-xl font-bold text-red-600">
                  {insights.diminishing_returns_byaat
                    ? `After ${insights.diminishing_returns_byaat - 1}${
                        insights.diminishing_returns_byaat - 1 === 1
                          ? "st"
                          : insights.diminishing_returns_byaat - 1 === 2
                          ? "nd"
                          : insights.diminishing_returns_byaat - 1 === 3
                          ? "rd"
                          : "th"
                      }`
                    : "Not yet"}
                </p>
                <p className="text-xs text-muted-foreground">Value starts declining</p>
              </div>
            </div>

            {/* Ideal Sell Windows */}
            <div className="mt-4 pt-4 border-t">
              <p className="text-sm font-medium mb-2">Ideal Sell Windows (Peak per Byaat):</p>
              <div className="flex flex-wrap gap-2">
                {insights.ideal_sell_windows?.map((window, i) => (
                  <Badge
                    key={i}
                    variant="outline"
                    className="py-1 px-2"
                  >
                    {window.byaat}
                    {window.byaat === 1 ? "st" : window.byaat === 2 ? "nd" : window.byaat === 3 ? "rd" : "th"}: 
                    {" "}{formatPrice(window.optimal_price)} @ {Math.round(window.optimal_age_months / 12 * 10) / 10}y
                  </Badge>
                ))}
              </div>
            </div>
          </CardContent>
        </Card>

        {/* AI Explanation */}
        <Card className="border-l-4 border-l-accent">
          <CardHeader className="pb-2">
            <div className="flex items-center gap-2">
              <div className="p-2 bg-accent/20 rounded-full">
                <Sparkles className="h-5 w-5 text-accent" />
              </div>
              <CardTitle className="text-lg">AI Expert Ki Salah - Lifecycle View</CardTitle>
            </div>
          </CardHeader>
          <CardContent>
            <div className="bg-accent/5 rounded-xl p-5 border border-accent/20">
              <p
                className="text-foreground leading-relaxed whitespace-pre-line text-sm"
                data-testid="lifecycle-ai-text"
              >
                {ai_explanation}
              </p>
            </div>
          </CardContent>
        </Card>
      </div>
    );
  };

  // Render comparison view
  const renderComparisonView = () => {
    if (!comparisonData) return null;

    const { comparison_data } = comparisonData;
    const byaatKeys = Object.keys(comparison_data).sort();

    // Prepare data for chart
    const chartData = [];
    const maxLength = Math.max(...byaatKeys.map((k) => comparison_data[k].data.length));

    for (let i = 0; i < maxLength; i++) {
      const point = { month_in_cycle: i };
      byaatKeys.forEach((key) => {
        const byaatData = comparison_data[key].data[i];
        if (byaatData) {
          point[key] = byaatData.price;
        }
      });
      chartData.push(point);
    }

    const colors = {
      byaat_1: "#3B82F6",
      byaat_2: "#10B981",
      byaat_3: "#F59E0B",
      byaat_4: "#EF4444",
    };

    return (
      <div className="space-y-6">
        <div className="h-[22rem] md:h-80">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={chartData} margin={{ top: 20, right: 30, left: 20, bottom: 20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
              <XAxis
                dataKey="month_in_cycle"
                tick={{ fill: "#64748B", fontSize: isMobile ? 12 : 11 }}
                interval={isMobile ? Math.max(Math.ceil(chartData.length / 6) - 1, 0) : 0}
                label={{
                  value: "Month in Cycle",
                  position: "bottom",
                  offset: 0,
                  fill: "#64748B",
                  fontSize: 12,
                }}
              />
              <YAxis
                tickFormatter={(value) => `₹${(value / 1000).toFixed(0)}K`}
                tick={{ fill: "#64748B", fontSize: isMobile ? 12 : 11 }}
              />
              <Tooltip
                formatter={(value, name) => [
                  formatPrice(value),
                  comparison_data[name]?.label || name,
                ]}
                cursor={{ stroke: "#64748B", strokeWidth: 2 }}
              />
              <Legend />

              {byaatKeys.map((key) => (
                <Line
                  key={key}
                  type="monotone"
                  dataKey={key}
                  name={comparison_data[key].label}
                  stroke={colors[key] || "#6B7280"}
                  strokeWidth={3}
                  dot={{ fill: colors[key] || "#6B7280", r: isMobile ? 5 : 4 }}
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        </div>

        {/* Comparison Summary */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {byaatKeys.map((key) => (
            <Card key={key} className="border-l-4" style={{ borderLeftColor: colors[key] }}>
              <CardContent className="pt-4">
                <p className="text-sm font-medium">{comparison_data[key].label}</p>
                <p className="text-2xl font-bold" style={{ fontFamily: "monospace" }}>
                  {formatPrice(comparison_data[key].peak_price)}
                </p>
                <p className="text-xs text-muted-foreground">
                  Multiplier: {(comparison_data[key].multiplier * 100).toFixed(0)}%
                </p>
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    );
  };

  return (
    <Card className="card-shadow mb-6" data-testid="full-lifecycle-card">
      <CardHeader>
        <div className="flex items-center justify-between flex-wrap gap-4">
          <div>
            <CardTitle style={{ fontFamily: "Merriweather, serif" }}>
              Pura Lifecycle Price Graph
            </CardTitle>
            <p className="text-sm text-muted-foreground mt-1">
              Janam se leke multiple byaat tak price ka safar, simple aur readable chart mein.
            </p>
          </div>
          <Button
            variant="outline"
            size="sm"
            onClick={fetchLifecycleData}
            disabled={loading}
            className="rounded-full"
          >
            {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <RefreshCw className="h-4 w-4" />}
          </Button>
        </div>

        {/* Controls */}
        <div className="flex flex-wrap items-center gap-6 mt-4 pt-4 border-t">
          {/* View Mode Toggle */}
          <div className="flex items-center gap-2">
            <Label htmlFor="view-mode" className="text-sm">Nazariya:</Label>
            <Select value={viewMode} onValueChange={setViewMode}>
              <SelectTrigger className="w-40" id="view-mode">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="single">Single Journey</SelectItem>
                <SelectItem value="comparison">Byaat Compare</SelectItem>
              </SelectContent>
            </Select>
          </div>

          {/* Max Byaats */}
          <div className="flex items-center gap-2">
            <Label htmlFor="max-byaats" className="text-sm">Byaats:</Label>
            <Select value={String(maxByaats)} onValueChange={(v) => setMaxByaats(Number(v))}>
              <SelectTrigger className="w-20" id="max-byaats">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="2">2</SelectItem>
                <SelectItem value="3">3</SelectItem>
                <SelectItem value="4">4</SelectItem>
                <SelectItem value="5">5</SelectItem>
              </SelectContent>
            </Select>
          </div>

          {viewMode === "single" && (
            <>
              {/* Include Growth Phase */}
              <div className="flex items-center gap-2">
                <Switch
                  id="growth-phase"
                  checked={includeGrowth}
                  onCheckedChange={setIncludeGrowth}
                />
                <Label htmlFor="growth-phase" className="text-sm">Growth Phase Dikhao</Label>
              </div>

              {/* Seasonal Overlay */}
              <div className="flex items-center gap-2">
                <Switch
                  id="seasonal"
                  checked={seasonalOverlay}
                  onCheckedChange={setSeasonalOverlay}
                />
                <Label htmlFor="seasonal" className="text-sm">Seasonal Effect Dikhao</Label>
              </div>
            </>
          )}
        </div>
      </CardHeader>

      <CardContent>
        {loading ? (
          <div className="flex items-center justify-center py-20">
            <Loader2 className="h-10 w-10 animate-spin text-primary" />
            <span className="ml-3 text-muted-foreground">Lifecycle data load ho raha hai...</span>
          </div>
        ) : viewMode === "single" ? (
          renderSingleLifecycle()
        ) : (
          renderComparisonView()
        )}
      </CardContent>
    </Card>
  );
};

export default FullLifecycleGraph;
