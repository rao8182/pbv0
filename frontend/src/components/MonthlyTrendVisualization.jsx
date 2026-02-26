import React, { useState, useMemo, useEffect, useCallback } from "react";
import axios from "axios";
import { toast } from "sonner";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Switch } from "@/components/ui/switch";
import { Label } from "@/components/ui/label";
import { Input } from "@/components/ui/input";
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from "@/components/ui/collapsible";
import {
  Tooltip as UITooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import {
  ComposedChart,
  Line,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
  ReferenceArea,
  Cell,
  Bar,
} from "recharts";
import {
  TrendingUp,
  TrendingDown,
  Calendar,
  Milk,
  Baby,
  Heart,
  Sun,
  Snowflake,
  Droplets,
  ChevronDown,
  Table2,
  BarChart3,
  Eye,
  Info,
  AlertTriangle,
  CheckCircle,
  ArrowUp,
  ArrowDown,
  Settings,
  Loader2,
  RefreshCw,
} from "lucide-react";
import { API } from "../App";

const formatPrice = (price) => {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(price);
};

// Event type icons and colors
const EVENT_CONFIG = {
  dry_period_start: { icon: Droplets, color: "#F59E0B", label: "Dry Period Start" },
  calving: { icon: Baby, color: "#10B981", label: "Calving" },
  byaat_change: { icon: ArrowUp, color: "#8B5CF6", label: "Byaat Increment" },
  seasonal_low: { icon: Snowflake, color: "#3B82F6", label: "Seasonal Low" },
  seasonal_peak: { icon: Sun, color: "#F97316", label: "Seasonal Peak" },
};

// Get ROI color based on value
const getROIColor = (roi) => {
  if (roi > 30) return "#10B981"; // Deep Green
  if (roi > 15) return "#84CC16"; // Light Green
  if (roi > 5) return "#EAB308";  // Yellow
  return "#EF4444"; // Red
};

const getROIZone = (roi) => {
  if (roi > 30) return "high";
  if (roi > 15) return "moderate";
  if (roi > 5) return "low";
  return "very_low";
};

const isMobileViewport = () => (typeof window !== "undefined" ? window.innerWidth < 768 : false);

const MonthlyTrendVisualization = ({ priceData: initialPriceData, roiIntelligence: initialRoiIntelligence, onAssumptionsChange, cattleDetails }) => {
  const [viewMode, setViewMode] = useState("summary"); // "summary" or "monthly"
  const [showBreakdownTable, setShowBreakdownTable] = useState(false);
  const [showAssumptions, setShowAssumptions] = useState(false);
  const [loading, setLoading] = useState(false);
  const [isMobile, setIsMobile] = useState(isMobileViewport);

  // Custom price data when purchase date is set (starts from purchase month)
  const [customPriceData, setCustomPriceData] = useState(null);
  const [customRoiIntelligence, setCustomRoiIntelligence] = useState(null);

  // Use custom data if available, otherwise use initial data
  const priceData = customPriceData || initialPriceData;
  const roiIntelligence = customRoiIntelligence || initialRoiIntelligence;

  // Operating assumptions (editable)
  const operatingParams = roiIntelligence?.operating_params || {};
  const [assumptions, setAssumptions] = useState({
    milk_price_per_liter: operatingParams.milk_price_per_liter || 55,
    feed_cost_per_day: operatingParams.feed_cost_per_day || 250,
    vet_maintenance_monthly: operatingParams.vet_maintenance_monthly || 1500,
    peak_milk_capacity: operatingParams.peak_daily_milk || 9,
  });

  // Investment details
  const [investmentDetails, setInvestmentDetails] = useState({
    purchase_date: "",
    purchase_price: "",
  });

  useEffect(() => {
    const handleResize = () => setIsMobile(isMobileViewport());
    handleResize();
    window.addEventListener("resize", handleResize);
    return () => window.removeEventListener("resize", handleResize);
  }, []);

  // Fetch new trajectory when purchase date changes
  const fetchTrajectoryFromPurchaseDate = useCallback(async (purchaseDate) => {
    if (!purchaseDate || !cattleDetails) return;
    
    setLoading(true);
    try {
      const response = await axios.post(`${API}/predict-trend`, {
        ...cattleDetails,
        purchase_date: purchaseDate, // This tells backend to start from this date
      });
      
      setCustomPriceData(response.data);
      setCustomRoiIntelligence(response.data.roi_intelligence);
      toast.success("Trajectory updated from purchase date!");
    } catch (error) {
      console.error("Error fetching trajectory:", error);
      toast.error("Failed to update trajectory");
    } finally {
      setLoading(false);
    }
  }, [cattleDetails]);

  const handleAssumptionChange = (key, value) => {
    const newAssumptions = {
      ...assumptions,
      [key]: parseFloat(value) || 0,
    };
    setAssumptions(newAssumptions);
    // Notify parent if callback provided
    if (onAssumptionsChange) {
      onAssumptionsChange({ ...newAssumptions, ...investmentDetails });
    }
  };

  const handleInvestmentChange = (key, value) => {
    const newInvestment = {
      ...investmentDetails,
      [key]: value,
    };
    setInvestmentDetails(newInvestment);
    
    // If purchase date is set, fetch new trajectory
    if (key === "purchase_date" && value) {
      fetchTrajectoryFromPurchaseDate(value);
    }
    
    // Notify parent if callback provided
    if (onAssumptionsChange) {
      onAssumptionsChange({ ...assumptions, ...newInvestment });
    }
  };

  // Reset to original data
  const resetToOriginal = () => {
    setCustomPriceData(null);
    setCustomRoiIntelligence(null);
    setInvestmentDetails({ purchase_date: "", purchase_price: "" });
    toast.info("Reset to original trajectory");
  };

  // Extract monthly predictions and ROI data
  const monthlyPredictions = useMemo(() => priceData?.monthly_predictions || [], [priceData]);
  const roiData = useMemo(() => roiIntelligence?.roi_data || [], [roiIntelligence]);
  const purchaseDateValue = investmentDetails.purchase_date;

  // Parse purchase date to find the purchase month index
  const purchaseMonthIndex = useMemo(() => {
    if (!investmentDetails.purchase_date || !monthlyPredictions.length) return -1;
    
    const purchaseDate = new Date(investmentDetails.purchase_date);
    const purchaseMonth = purchaseDate.getMonth(); // 0-11
    const purchaseYear = purchaseDate.getFullYear();
    
    // Find matching month in predictions by comparing both month and year
    const idx = monthlyPredictions.findIndex(m => {
      const label = m.month_year || m.calendar_month;
      // Parse the label like "Feb'26" or "Jan'27"
      const match = label.match(/([A-Za-z]+)'?(\d{2})/);
      if (!match) return false;
      
      const monthNames = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
      const labelMonth = monthNames.findIndex(m => m.toLowerCase() === match[1].toLowerCase().substring(0, 3));
      const labelYear = 2000 + parseInt(match[2]); // Convert '26' to 2026
      
      return labelMonth === purchaseMonth && labelYear === purchaseYear;
    });
    
    return idx;
  }, [investmentDetails.purchase_date, monthlyPredictions]);

  // Get purchase price
  const purchasePrice = parseInt(investmentDetails.purchase_price) || 0;
  const hasInvestmentData = purchasePrice > 0 && purchaseMonthIndex >= 0;
  
  // Check if purchase date is outside trajectory range
  const isPurchaseBeforeTrajectory = useMemo(() => {
    if (!investmentDetails.purchase_date || !monthlyPredictions.length) return false;
    
    const purchaseDate = new Date(investmentDetails.purchase_date);
    const firstMonth = monthlyPredictions[0];
    const label = firstMonth?.month_year || firstMonth?.calendar_month || '';
    const match = label.match(/([A-Za-z]+)'?(\d{2})/);
    if (!match) return false;
    
    const monthNames = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
    const firstMonthIdx = monthNames.findIndex(m => m.toLowerCase() === match[1].toLowerCase().substring(0, 3));
    const firstYear = 2000 + parseInt(match[2]);
    const firstDate = new Date(firstYear, firstMonthIdx, 1);
    
    return purchaseDate < firstDate;
  }, [investmentDetails.purchase_date, monthlyPredictions]);

  // Merge monthly predictions with ROI data - recalculate based on investment
  const chartData = useMemo(() => {
    if (!monthlyPredictions || monthlyPredictions.length === 0) return [];

    // Calculate cumulative values from purchase date
    let cumulativeMilkRevenue = 0;
    let cumulativeOperatingCost = 0;

    return monthlyPredictions.map((month, index) => {
      const roi = roiData[index] || {};
      const capitalRoi = roi.capital_roi || {};
      const cashflowRoi = roi.cashflow_roi || {};
      const riskAdj = roi.risk_adjusted || {};
      
      // Detect lifecycle events
      const events = [];
      
      // Check for dry period start
      if (month.is_dry_period && (index === 0 || !monthlyPredictions[index - 1]?.is_dry_period)) {
        events.push("dry_period_start");
      }
      
      // Check for calving (fresh calved after dry)
      if (index > 0 && monthlyPredictions[index - 1]?.is_dry_period && !month.is_dry_period) {
        events.push("calving");
      }
      
      // Check for byaat change
      if (index > 0 && month.byaat !== monthlyPredictions[index - 1]?.byaat) {
        events.push("byaat_change");
      }
      
      // Seasonal indicators (simplified)
      const calMonth = month.calendar_month;
      if (calMonth === "Jul" || calMonth === "Aug") {
        events.push("seasonal_low");
      }
      if (calMonth === "Apr" || calMonth === "May") {
        events.push("seasonal_peak");
      }

      // Calculate milk factor from lactation stage
      let milkFactor = 1.0;
      const stage = month.lactation_stage || "";
      if (stage.includes("0-15") || stage.includes("Peak")) milkFactor = 1.0;
      else if (stage.includes("15-30")) milkFactor = 0.95;
      else if (stage.includes("30-60")) milkFactor = 0.90;
      else if (stage.includes("60-90")) milkFactor = 0.85;
      else if (stage.includes("90+")) milkFactor = 0.75;
      if (month.is_dry_period) milkFactor = 0;

      // Calculate values based on investment details
      let capitalGain = 0;
      let capitalRoiPercent = 0;
      let totalMilkRevenue = 0;
      let totalOperatingCost = 0;
      let netCashflow = 0;
      let riskAdjustedRoi = 0;
      let isBeforePurchase = false;
      let isPurchaseMonth = false;
      let holdingMonths = 0;
      let monthProfit = 0;

      if (hasInvestmentData) {
        // Investment-based calculations
        if (index < purchaseMonthIndex) {
          // Before purchase - show as not applicable
          isBeforePurchase = true;
        } else if (index === purchaseMonthIndex) {
          // Purchase month - calculate partial month from purchase date to month end
          isPurchaseMonth = true;
          capitalGain = month.price - purchasePrice;

          // Calculate remaining days in purchase month
              const pDate = new Date(purchaseDateValue);
          const daysInMonth = new Date(pDate.getFullYear(), pDate.getMonth() + 1, 0).getDate();
          const remainingDays = daysInMonth - pDate.getDate();

          const peakMilk = assumptions.peak_milk_capacity || 9;
          const milkPrice = assumptions.milk_price_per_liter || 55;
          const feedCost = assumptions.feed_cost_per_day || 250;
          const vetCost = assumptions.vet_maintenance_monthly || 1500;

          const partialMilkRevenue = peakMilk * milkFactor * milkPrice * remainingDays;
          const partialOperatingCost = feedCost * remainingDays + (vetCost * remainingDays / 30);

          cumulativeMilkRevenue = partialMilkRevenue;
          cumulativeOperatingCost = partialOperatingCost;
          totalMilkRevenue = cumulativeMilkRevenue;
          totalOperatingCost = cumulativeOperatingCost;
          netCashflow = totalMilkRevenue - totalOperatingCost;
          monthProfit = partialMilkRevenue - partialOperatingCost;

          const cashflowRoiPct = (netCashflow / purchasePrice) * 100;
          const combinedRoiPct = ((capitalGain / purchasePrice) * 100) + cashflowRoiPct;
          const riskScore = riskAdj.risk_probability_score || 0.85;
          riskAdjustedRoi = combinedRoiPct * riskScore;
        } else {
          // After purchase - calculate from purchase price
          holdingMonths = index - purchaseMonthIndex;
          
          // Capital Gain = Current Price - Purchase Price
          capitalGain = month.price - purchasePrice;
          capitalRoiPercent = (capitalGain / purchasePrice) * 100;
          
          // Cumulative milk revenue and operating costs
          const peakMilk = assumptions.peak_milk_capacity || 9;
          const milkPrice = assumptions.milk_price_per_liter || 55;
          const feedCost = assumptions.feed_cost_per_day || 250;
          const vetCost = assumptions.vet_maintenance_monthly || 1500;
          
          // Add this month's milk revenue (based on milk factor)
          const monthlyMilkRevenue = peakMilk * milkFactor * milkPrice * 30;
          const monthlyOperatingCost = feedCost * 30 + vetCost;
          monthProfit = monthlyMilkRevenue - monthlyOperatingCost;
          
          cumulativeMilkRevenue += monthlyMilkRevenue;
          cumulativeOperatingCost += monthlyOperatingCost;
          
          totalMilkRevenue = cumulativeMilkRevenue;
          totalOperatingCost = cumulativeOperatingCost;
          netCashflow = totalMilkRevenue - totalOperatingCost;
          
          // Combined ROI
          const cashflowRoiPercent = (netCashflow / purchasePrice) * 100;
          const combinedRoi = capitalRoiPercent + cashflowRoiPercent;
          
          // Risk adjustment
          const riskScore = riskAdj.risk_probability_score || 0.85;
          riskAdjustedRoi = combinedRoi * riskScore;
        }
      } else {
        // No investment data - use original values from API
        capitalGain = capitalRoi.capital_gain || 0;
        capitalRoiPercent = capitalRoi.capital_roi_percent || 0;
        totalMilkRevenue = cashflowRoi.total_milk_revenue || 0;
        totalOperatingCost = cashflowRoi.total_operating_cost || 0;
        netCashflow = cashflowRoi.net_cashflow || 0;
        riskAdjustedRoi = riskAdj.risk_adjusted_roi || roi.roi_percent || 0;
      }

      const expectedSellPrice = capitalRoi.expected_sell_price || roi.future_peak_price || month.price;
      const monthsToSell = capitalRoi.holding_period_months || roi.months_to_peak || 0;
      
      return {
        ...month,
        monthIndex: index + 1,
        monthLabel: month.month_year || month.calendar_month,
        milkFactor: milkFactor,
        // Display price: purchase month shows user's purchase price
        displayPrice: (hasInvestmentData && isPurchaseMonth) ? purchasePrice : month.price,
        modelPrice: month.price,
        // ROI percentages
        capitalRoi: capitalRoiPercent,
        cashflowRoi: hasInvestmentData ? (netCashflow / (purchasePrice || 1)) * 100 : (cashflowRoi.cashflow_roi_percent || 0),
        riskAdjustedRoi: riskAdjustedRoi,
        // Rupee amounts
        capitalGain: capitalGain,
        expectedSellPrice: expectedSellPrice,
        totalMilkRevenue: totalMilkRevenue,
        totalOperatingCost: totalOperatingCost,
        netCashflow: netCashflow,
        monthProfit: monthProfit,
        // Net ROI (₹) = capital gain + net cashflow
        netRoiRupees: capitalGain + netCashflow,
        monthsToSell: monthsToSell,
        holdingMonths: holdingMonths,
        // Investment status
        isBeforePurchase: isBeforePurchase,
        isPurchaseMonth: isPurchaseMonth,
        // Other
        riskScore: riskAdj.risk_probability_score || 0.85,
        roiColor: getROIColor(riskAdjustedRoi),
        roiZone: getROIZone(riskAdjustedRoi),
        events: events,
        isBestBuy: month.calendar_month === priceData.best_buy_month,
        isBestSell: month.calendar_month === priceData.best_sell_month,
      };
    });
  }, [monthlyPredictions, roiData, priceData, hasInvestmentData, purchaseMonthIndex, purchasePrice, assumptions, purchaseDateValue]);

  // Calculate price range for Y-axis (include purchase price in range)
  const prices = chartData.map(d => d.displayPrice).filter(p => p > 0);
  const minPrice = Math.min(...prices) * 0.95;
  const maxPrice = Math.max(...prices) * 1.05;
  const xAxisInterval = useMemo(() => {
    if (!chartData.length) return 0;
    const maxLabels = isMobile ? (viewMode === "monthly" ? 5 : 6) : chartData.length;
    return Math.max(Math.ceil(chartData.length / maxLabels) - 1, 0);
  }, [chartData.length, isMobile, viewMode]);

  // Generate ROI heatmap areas
  const roiAreas = useMemo(() => {
    if (!chartData || chartData.length === 0) return [];
    
    const areas = [];
    let currentZone = null;
    let startIndex = 0;

    chartData.forEach((data, index) => {
      if (data.roiZone !== currentZone) {
        if (currentZone !== null && index > 0) {
          areas.push({
            startMonth: chartData[startIndex].monthLabel,
            endMonth: chartData[index - 1].monthLabel,
            zone: currentZone,
            startIndex,
            endIndex: index - 1,
          });
        }
        currentZone = data.roiZone;
        startIndex = index;
      }
    });

    // Add final area
    if (currentZone !== null) {
      areas.push({
        startMonth: chartData[startIndex].monthLabel,
        endMonth: chartData[chartData.length - 1].monthLabel,
        zone: currentZone,
        startIndex,
        endIndex: chartData.length - 1,
      });
    }

    return areas;
  }, [chartData]);

  // Custom tooltip for detailed view
  const DetailedTooltip = ({ active, payload }) => {
    if (active && payload && payload.length) {
      const data = payload[0].payload;
      
      return (
        <div className="bg-white p-4 rounded-xl shadow-lg border border-border max-w-sm">
          <div className="flex items-center justify-between mb-2">
            <p className="font-semibold text-foreground">{data.monthLabel}</p>
            <Badge variant="outline" className="text-xs">Month {data.monthIndex}</Badge>
          </div>

          {/* Price */}
          <p className="text-2xl font-bold text-primary" style={{ fontFamily: "monospace" }}>
            {formatPrice(data.displayPrice)}
          </p>

          {/* Lifecycle State */}
          <div className="mt-3 pt-3 border-t space-y-2 text-xs">
            <div className="grid grid-cols-2 gap-2">
              <div className="flex items-center gap-1">
                <Milk className="h-3 w-3 text-blue-500" />
                <span className="text-muted-foreground truncate">{data.lactation_stage}</span>
              </div>
              <div className="flex items-center gap-1">
                <Baby className="h-3 w-3 text-purple-500" />
                <span className="text-muted-foreground">Byaat: {data.byaat}</span>
              </div>
              <div className="flex items-center gap-1">
                <Heart className="h-3 w-3 text-pink-500" />
                <span className="text-muted-foreground">{data.pregnancy_status}</span>
              </div>
              <div className="flex items-center gap-1">
                <Calendar className="h-3 w-3 text-gray-500" />
                <span className="text-muted-foreground">Day {data.days_since_calving || 0}</span>
              </div>
            </div>

            {/* ROI Breakdown */}
            <div className="pt-2 border-t">
              <p className="font-medium text-foreground mb-1">ROI Breakdown:</p>
              <div className="grid grid-cols-3 gap-1 text-xs">
                <div className="bg-blue-50 p-1 rounded text-center">
                  <p className="text-blue-700 font-semibold">{data.capitalRoi?.toFixed(1)}%</p>
                  <p className="text-blue-600 text-[10px]">Capital</p>
                </div>
                <div className="bg-green-50 p-1 rounded text-center">
                  <p className="text-green-700 font-semibold">{data.cashflowRoi?.toFixed(1)}%</p>
                  <p className="text-green-600 text-[10px]">Cashflow</p>
                </div>
                <div className="bg-orange-50 p-1 rounded text-center">
                  <p className="text-orange-700 font-semibold">{data.riskAdjustedRoi?.toFixed(1)}%</p>
                  <p className="text-orange-600 text-[10px]">Risk-Adj</p>
                </div>
              </div>
            </div>

            {/* Risk Score */}
            <div className="flex items-center justify-between pt-1">
              <span className="text-muted-foreground">Risk Score:</span>
              <span className="font-medium">{(data.riskScore * 100).toFixed(0)}%</span>
            </div>

            {/* Milk Factor */}
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Milk Factor:</span>
              <span className="font-medium">{(data.milkFactor * 100).toFixed(0)}%</span>
            </div>
          </div>

          {/* Events */}
          {data.events && data.events.length > 0 && (
            <div className="mt-2 pt-2 border-t flex flex-wrap gap-1">
              {data.events.map((event, i) => {
                const config = EVENT_CONFIG[event];
                const Icon = config?.icon || Info;
                return (
                  <Badge
                    key={i}
                    className="text-[10px]"
                    style={{ backgroundColor: config?.color + "20", color: config?.color }}
                  >
                    <Icon className="h-3 w-3 mr-1" />
                    {config?.label}
                  </Badge>
                );
              })}
            </div>
          )}

          {/* Buy/Sell indicators */}
          {data.isBestBuy && (
            <Badge className="mt-2 bg-green-600 text-white">Best Buy</Badge>
          )}
          {data.isBestSell && (
            <Badge className="mt-2 bg-orange-600 text-white">Best Sell</Badge>
          )}
        </div>
      );
    }
    return null;
  };

  // Custom dot renderer with event markers
  const CustomDot = (props) => {
    const { cx, cy, payload, index } = props;
    const hasEvents = payload.events && payload.events.length > 0;
    
    // Best buy/sell markers
    if (payload.isBestBuy) {
      return (
        <g key={`dot-${index}`}>
          <circle cx={cx} cy={cy} r={isMobile ? 12 : 10} fill="#10B981" stroke="#fff" strokeWidth={2} />
          <text x={cx} y={cy + 4} textAnchor="middle" fill="#fff" fontSize={10} fontWeight="bold">B</text>
        </g>
      );
    }
    if (payload.isBestSell) {
      return (
        <g key={`dot-${index}`}>
          <circle cx={cx} cy={cy} r={isMobile ? 12 : 10} fill="#F97316" stroke="#fff" strokeWidth={2} />
          <text x={cx} y={cy + 4} textAnchor="middle" fill="#fff" fontSize={10} fontWeight="bold">S</text>
        </g>
      );
    }

    // Event markers
    if (hasEvents && viewMode === "monthly") {
      const eventColor = EVENT_CONFIG[payload.events[0]]?.color || "#6B7280";
      return (
        <g key={`dot-${index}`}>
          <circle cx={cx} cy={cy} r={6} fill={eventColor} stroke="#fff" strokeWidth={2} />
          <line x1={cx} y1={cy + 6} x2={cx} y2={cy + 20} stroke={eventColor} strokeWidth={2} strokeDasharray="2 2" />
        </g>
      );
    }

    if (isMobile && viewMode === "monthly") {
      return null;
    }

    // Regular dot - colored by ROI zone in monthly view
    const dotColor = viewMode === "monthly" ? payload.roiColor : "#2F855A";
    return (
      <circle
        key={`dot-${index}`}
        cx={cx}
        cy={cy}
        r={viewMode === "monthly" ? 5 : isMobile ? 5 : 4}
        fill={dotColor}
        stroke="#fff"
        strokeWidth={1}
      />
    );
  };

  if (!chartData || chartData.length === 0) {
    return null;
  }

  return (
    <Card className="card-shadow mb-6" data-testid="monthly-trend-card">
      <CardHeader>
        <div className="flex items-center justify-between flex-wrap gap-4">
          <div>
            <CardTitle className="flex items-center gap-2" style={{ fontFamily: "Merriweather, serif" }}>
              <BarChart3 className="h-6 w-6 text-primary" />
              15 Mahine ka Price Trend
            </CardTitle>
            <p className="text-sm text-muted-foreground mt-1">
              {viewMode === "monthly" 
                ? "Har mahine ka detail: ROI zone aur lifecycle events ke saath" 
                : "Seedha view: buy/sell ka clear signal"}
            </p>
          </div>
          
          {/* View Mode Toggle */}
          <div className="flex items-center gap-4">
            <div className="flex items-center gap-2 bg-slate-100 rounded-lg p-1">
              <Button
                variant={viewMode === "summary" ? "default" : "ghost"}
                size="sm"
                onClick={() => setViewMode("summary")}
                className="h-8"
              >
                <Eye className="h-4 w-4 mr-1" />
                Simple View
              </Button>
              <Button
                variant={viewMode === "monthly" ? "default" : "ghost"}
                size="sm"
                onClick={() => setViewMode("monthly")}
                className="h-8"
                data-testid="monthly-view-btn"
              >
                <Table2 className="h-4 w-4 mr-1" />
                Mahina Detail
              </Button>
            </div>
          </div>
        </div>
      </CardHeader>

      <CardContent className="space-y-4">
        {/* Edit Assumptions (Collapsible) */}
        <Collapsible open={showAssumptions} onOpenChange={setShowAssumptions}>
          <div className="flex items-center justify-between bg-slate-50 rounded-lg p-3 border">
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <Settings className="h-4 w-4" />
              <span>
                {investmentDetails.purchase_price ? (
                  <>Investment: ₹{parseInt(investmentDetails.purchase_price).toLocaleString('en-IN')} | </>
                ) : null}
                Milk ₹{assumptions.milk_price_per_liter}/L | Feed ₹{assumptions.feed_cost_per_day}/day | 
                Peak {assumptions.peak_milk_capacity}L/day
              </span>
            </div>
            <CollapsibleTrigger asChild>
              <Button variant="ghost" size="sm" data-testid="edit-assumptions-btn">
                <Settings className="h-4 w-4 mr-1" />
                Badlein
                <ChevronDown
                  className={`h-4 w-4 ml-1 transition-transform ${showAssumptions ? "rotate-180" : ""}`}
                />
              </Button>
            </CollapsibleTrigger>
          </div>
          <CollapsibleContent className="mt-3 space-y-4">
            {/* Investment Details Section */}
            <div className="p-4 bg-accent/5 rounded-lg border border-accent/20">
              <h4 className="text-sm font-semibold text-foreground mb-3 flex items-center gap-2">
                <Calendar className="h-4 w-4 text-accent" />
                Investment Details (Aapka Khareed)
              </h4>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="space-y-1">
                  <Label className="text-xs text-muted-foreground">Kab khareeda tha? (Purchase Date)</Label>
                  <Input
                    type="date"
                    value={investmentDetails.purchase_date}
                    onChange={(e) => handleInvestmentChange("purchase_date", e.target.value)}
                    max={new Date().toISOString().split("T")[0]}
                    className="h-10"
                    data-testid="investment-purchase-date"
                  />
                </div>
                <div className="space-y-1">
                  <Label className="text-xs text-muted-foreground">Kitne mein khareeda tha? (₹)</Label>
                  <Input
                    type="number"
                    placeholder="e.g., 85000"
                    value={investmentDetails.purchase_price}
                    onChange={(e) => handleInvestmentChange("purchase_price", e.target.value)}
                    className="h-10"
                    data-testid="investment-purchase-price"
                  />
                </div>
              </div>
            </div>

            {/* Operating Assumptions Section */}
            <div className="p-4 bg-slate-50 rounded-lg border">
              <h4 className="text-sm font-semibold text-foreground mb-3 flex items-center gap-2">
                <Milk className="h-4 w-4 text-green-600" />
                Assumptions (Cashflow ROI ke liye)
              </h4>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                <div className="space-y-1">
                  <Label className="text-xs text-muted-foreground">Milk Price (₹/L)</Label>
                  <Input
                    type="number"
                    value={assumptions.milk_price_per_liter}
                    onChange={(e) => handleAssumptionChange("milk_price_per_liter", e.target.value)}
                    className="h-9"
                    data-testid="assumption-milk-price"
                  />
                </div>
                <div className="space-y-1">
                  <Label className="text-xs text-muted-foreground">Feed Cost (₹/day)</Label>
                  <Input
                    type="number"
                    value={assumptions.feed_cost_per_day}
                    onChange={(e) => handleAssumptionChange("feed_cost_per_day", e.target.value)}
                    className="h-9"
                    data-testid="assumption-feed-cost"
                  />
                </div>
                <div className="space-y-1">
                  <Label className="text-xs text-muted-foreground">Vet/Maint (₹/month)</Label>
                  <Input
                    type="number"
                    value={assumptions.vet_maintenance_monthly}
                    onChange={(e) => handleAssumptionChange("vet_maintenance_monthly", e.target.value)}
                    className="h-9"
                    data-testid="assumption-vet-cost"
                  />
                </div>
                <div className="space-y-1">
                  <Label className="text-xs text-muted-foreground">Peak Milk (L/day)</Label>
                  <Input
                    type="number"
                    step="0.5"
                    value={assumptions.peak_milk_capacity}
                    onChange={(e) => handleAssumptionChange("peak_milk_capacity", e.target.value)}
                    className="h-9"
                    data-testid="assumption-peak-milk"
                  />
                </div>
              </div>
            </div>

            <p className="text-xs text-muted-foreground px-1">
              Note: Purchase details se aapka actual ROI nikalta hai. Assumptions badalne se mostly cashflow ROI badalta hai.
            </p>
          </CollapsibleContent>
        </Collapsible>

        {/* ROI Heatmap Legend (Monthly View Only) */}
        {viewMode === "monthly" && (
          <div className="flex flex-wrap justify-center gap-4 text-sm mb-2">
            <div className="flex items-center gap-2">
              <div className="w-4 h-4 rounded" style={{ backgroundColor: "#10B981" }} />
              <span>ROI &gt;30%</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-4 h-4 rounded" style={{ backgroundColor: "#84CC16" }} />
              <span>ROI 15-30%</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-4 h-4 rounded" style={{ backgroundColor: "#EAB308" }} />
              <span>ROI 5-15%</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-4 h-4 rounded" style={{ backgroundColor: "#EF4444" }} />
              <span>ROI &lt;5%</span>
            </div>
          </div>
        )}

        {/* Enhanced Chart */}
        <div className="h-[24rem] md:h-80" data-testid="monthly-trend-chart">
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart data={chartData} margin={{ top: 20, right: 30, left: 20, bottom: 20 }}>
              <defs>
                <linearGradient id="priceGradient" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#2F855A" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#2F855A" stopOpacity={0} />
                </linearGradient>
                {/* ROI zone gradients */}
                <linearGradient id="roiHigh" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#10B981" stopOpacity={0.2} />
                  <stop offset="100%" stopColor="#10B981" stopOpacity={0.05} />
                </linearGradient>
                <linearGradient id="roiModerate" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#84CC16" stopOpacity={0.2} />
                  <stop offset="100%" stopColor="#84CC16" stopOpacity={0.05} />
                </linearGradient>
                <linearGradient id="roiLow" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#EAB308" stopOpacity={0.2} />
                  <stop offset="100%" stopColor="#EAB308" stopOpacity={0.05} />
                </linearGradient>
                <linearGradient id="roiVeryLow" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#EF4444" stopOpacity={0.2} />
                  <stop offset="100%" stopColor="#EF4444" stopOpacity={0.05} />
                </linearGradient>
              </defs>

              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />

              {/* ROI Heatmap Background (Monthly View) */}
              {viewMode === "monthly" && roiAreas.map((area, i) => (
                <ReferenceArea
                  key={i}
                  x1={area.startMonth}
                  x2={area.endMonth}
                  fill={`url(#roi${area.zone.charAt(0).toUpperCase() + area.zone.slice(1).replace('_', '')})`}
                  strokeOpacity={0}
                />
              ))}

              {/* Event markers as reference lines (Monthly View) */}
              {viewMode === "monthly" && chartData.filter(d => d.events?.includes("calving")).map((d, i) => (
                <ReferenceLine
                  key={`calving-${i}`}
                  x={d.monthLabel}
                  stroke="#10B981"
                  strokeWidth={2}
                  strokeDasharray="5 5"
                  label={isMobile ? undefined : { value: "Calving", fill: "#10B981", fontSize: 10, position: "top" }}
                />
              ))}

              {viewMode === "monthly" && chartData.filter(d => d.events?.includes("dry_period_start")).map((d, i) => (
                <ReferenceLine
                  key={`dry-${i}`}
                  x={d.monthLabel}
                  stroke="#F59E0B"
                  strokeWidth={2}
                  strokeDasharray="5 5"
                  label={isMobile ? undefined : { value: "Dry", fill: "#F59E0B", fontSize: 10, position: "top" }}
                />
              ))}

              <XAxis
                dataKey="monthLabel"
                tick={{ fill: "#64748B", fontSize: isMobile ? 12 : 11 }}
                axisLine={{ stroke: "#CBD5E0" }}
                interval={xAxisInterval}
                minTickGap={isMobile ? 18 : 8}
                angle={viewMode === "monthly" && isMobile ? -55 : viewMode === "monthly" ? -45 : 0}
                textAnchor={viewMode === "monthly" ? "end" : "middle"}
                height={viewMode === "monthly" ? (isMobile ? 72 : 60) : 34}
              />
              
              <YAxis
                tickFormatter={(value) => `₹${(value / 1000).toFixed(0)}K`}
                  tick={{ fill: "#64748B", fontSize: isMobile ? 12 : 11 }}
                  axisLine={{ stroke: "#CBD5E0" }}
                  domain={[minPrice, maxPrice]}
              />

              {/* Secondary Y-axis for ROI (Monthly View) */}
              {viewMode === "monthly" && (
                <YAxis
                  yAxisId="roi"
                  orientation="right"
                  tickFormatter={(value) => `${value}%`}
                  tick={{ fill: "#F59E0B", fontSize: isMobile ? 12 : 11 }}
                  domain={[0, 60]}
                  label={{ value: "ROI %", angle: 90, position: "insideRight", fill: "#F59E0B", fontSize: 11 }}
                />
              )}

              <Tooltip
                content={viewMode === "monthly" ? <DetailedTooltip /> : undefined}
                cursor={{ stroke: "#64748B", strokeWidth: 2, strokeDasharray: "4 4" }}
                wrapperStyle={{ outline: "none" }}
              />

              {/* Purchase Price Reference Line */}
              {hasInvestmentData && (
                <ReferenceLine
                  y={purchasePrice}
                  stroke="#8B5CF6"
                  strokeWidth={2}
                  strokeDasharray="6 4"
                  label={{ value: `Purchase ₹${(purchasePrice/1000).toFixed(0)}K`, fill: "#8B5CF6", fontSize: 11, fontWeight: "bold" }}
                />
              )}

              {/* Buy/Sell Reference Lines */}
              <ReferenceLine
                y={priceData.best_buy_price}
                stroke="#10B981"
                strokeDasharray="8 4"
                label={isMobile ? undefined : { value: "Buy Level", fill: "#10B981", fontSize: 10 }}
              />
              <ReferenceLine
                y={priceData.best_sell_price}
                stroke="#F97316"
                strokeDasharray="8 4"
                label={isMobile ? undefined : { value: "Sell Level", fill: "#F97316", fontSize: 10 }}
              />

              {/* Price Area/Line */}
              <Area
                type="monotone"
                dataKey="displayPrice"
                stroke="#2F855A"
                strokeWidth={3}
                fill="url(#priceGradient)"
                dot={<CustomDot />}
                activeDot={{ r: isMobile ? 10 : 8, fill: "#2F855A", stroke: "#fff", strokeWidth: 2 }}
              />

              {/* ROI Line (Monthly View) */}
              {viewMode === "monthly" && (
                <Line
                  yAxisId="roi"
                  type="monotone"
                  dataKey="riskAdjustedRoi"
                  stroke="#F59E0B"
                  strokeWidth={2}
                  strokeDasharray="5 5"
                  dot={false}
                  name="Risk-Adj ROI"
                />
              )}
            </ComposedChart>
          </ResponsiveContainer>
        </div>

        {/* Event Legend (Monthly View) */}
        {viewMode === "monthly" && (
          <div className="flex flex-wrap justify-center gap-3 text-xs">
            {Object.entries(EVENT_CONFIG).map(([key, config]) => {
              const Icon = config.icon;
              return (
                <div key={key} className="flex items-center gap-1">
                  <Icon className="h-3 w-3" style={{ color: config.color }} />
                  <span style={{ color: config.color }}>{config.label}</span>
                </div>
              );
            })}
          </div>
        )}

        {/* Monthly Breakdown Table Toggle */}
        <Collapsible open={showBreakdownTable} onOpenChange={setShowBreakdownTable}>
          <CollapsibleTrigger asChild>
            <Button variant="outline" className="w-full" data-testid="show-monthly-breakdown-btn">
              <Table2 className="h-4 w-4 mr-2" />
              {showBreakdownTable ? "Hide" : "Show"} Mahina Breakdown
              {hasInvestmentData && (
                <Badge className="ml-2 text-xs bg-accent">From Purchase</Badge>
              )}
              <ChevronDown className={`h-4 w-4 ml-2 transition-transform ${showBreakdownTable ? "rotate-180" : ""}`} />
            </Button>
          </CollapsibleTrigger>
          <CollapsibleContent className="mt-4">
            {/* Investment Info Banner */}
            {purchasePrice > 0 && investmentDetails.purchase_date && (
              <div className={`mb-3 p-3 rounded-lg border flex items-center justify-between ${
                isPurchaseBeforeTrajectory 
                  ? "bg-yellow-50 border-yellow-300" 
                  : hasInvestmentData 
                  ? "bg-accent/10 border-accent/30"
                  : "bg-slate-50 border-slate-200"
              }`}>
                <div className="flex items-center gap-2 text-sm">
                  <Calendar className="h-4 w-4 text-accent" />
                  <span>
                    Purchase: <strong>{formatPrice(purchasePrice)}</strong> on{" "}
                    <strong>{new Date(investmentDetails.purchase_date).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })}</strong>
                  </span>
                </div>
                {isPurchaseBeforeTrajectory ? (
                  <Badge variant="outline" className="text-xs bg-yellow-100 text-yellow-800 border-yellow-400">
                    Purchase date is before trajectory start
                  </Badge>
                ) : hasInvestmentData ? (
                  <Badge variant="outline" className="text-xs">
                    All ROI calculated from purchase
                  </Badge>
                ) : (
                  <Badge variant="outline" className="text-xs text-muted-foreground">
                    Purchase month not found in trajectory
                  </Badge>
                )}
              </div>
            )}
            <div className="overflow-x-auto rounded-lg border">
              <table className="w-full text-sm" data-testid="monthly-breakdown-table">
                <thead className="bg-slate-100">
                  <tr>
                    <th className="p-2 text-left font-semibold">Month</th>
                    <th className="p-2 text-right font-semibold">Price (₹)</th>
                    <th className="p-2 text-left font-semibold">Lactation</th>
                    <th className="p-2 text-center font-semibold">Byaat</th>
                    <th className="p-2 text-right font-semibold text-blue-600">Trade Gain (₹)</th>
                    <th className="p-2 text-right font-semibold text-green-600">Milk Revenue (₹)</th>
                    <th className="p-2 text-right font-semibold text-red-600">Maintenance Cost (₹)</th>
                    <th className="p-2 text-right font-semibold text-teal-600">Monthly Profit (₹)</th>
                    <th className="p-2 text-right font-semibold text-green-600">Cumulative Milk Profit (₹)</th>
                    <th className="p-2 text-right font-semibold text-purple-600">Cumulative Profit (₹)</th>
                    <th className="p-2 text-right font-semibold text-orange-600">Risk-Adj ROI %</th>
                    <th className="p-2 text-center font-semibold">Events</th>
                  </tr>
                </thead>
                <tbody>
                  {chartData.map((row, i) => (
                    <tr
                      key={i}
                      className={`border-t ${
                        row.isPurchaseMonth 
                          ? "bg-accent/20 border-accent" 
                          : row.isBeforePurchase 
                          ? "bg-slate-50 opacity-50" 
                          : row.isBestBuy 
                          ? "bg-green-50" 
                          : row.isBestSell 
                          ? "bg-orange-50" 
                          : ""
                      }`}
                    >
                      <td className="p-2 font-medium whitespace-nowrap">
                        {row.monthLabel}
                        {row.isPurchaseMonth && <Badge className="ml-1 text-[10px] bg-accent text-white">Purchase</Badge>}
                        {!hasInvestmentData && row.isBestBuy && <Badge className="ml-1 text-[10px] bg-green-600">Buy</Badge>}
                        {row.isBestSell && <Badge className="ml-1 text-[10px] bg-orange-600">Sell</Badge>}
                      </td>
                      <td className="p-2 text-right font-mono">
                        {formatPrice(row.displayPrice)}
                        {row.isPurchaseMonth && <span className="text-[10px] text-muted-foreground ml-1">(paid)</span>}
                      </td>
                      <td className="p-2 text-xs whitespace-nowrap">
                        {row.lactation_stage?.split(' ')[0]}
                        {row.is_dry_period && (
                          <Badge variant="outline" className="ml-1 text-[10px] text-orange-600">Dry</Badge>
                        )}
                      </td>
                      <td className="p-2 text-center">{row.byaat}</td>
                      
                      {/* Capital Gain (₹) */}
                      <td className="p-2 text-right">
                        {row.isBeforePurchase ? (
                          <span className="text-muted-foreground">-</span>
                        ) : (
                          <span className={`font-mono ${row.capitalGain >= 0 ? "text-blue-600" : "text-red-600"}`}>
                            {row.capitalGain >= 0 ? "+" : ""}{formatPrice(row.capitalGain)}
                          </span>
                        )}
                      </td>
                      
                      {/* Milk Revenue (₹) */}
                      <td className="p-2 text-right">
                        {row.isBeforePurchase ? (
                          <span className="text-muted-foreground">-</span>
                        ) : (
                          <span className="font-mono text-green-600">
                            +{formatPrice(row.totalMilkRevenue)}
                          </span>
                        )}
                      </td>
                      
                      {/* Op. Cost (₹) */}
                      <td className="p-2 text-right">
                        {row.isBeforePurchase ? (
                          <span className="text-muted-foreground">-</span>
                        ) : (
                          <span className="font-mono text-red-600">
                            -{formatPrice(row.totalOperatingCost)}
                          </span>
                        )}
                      </td>
                      
                      {/* Monthly Profit (₹) - this month only */}
                      <td className="p-2 text-right">
                        {row.isBeforePurchase ? (
                          <span className="text-muted-foreground">-</span>
                        ) : (
                          <span className={`font-mono ${row.monthProfit >= 0 ? "text-teal-600" : "text-red-600"}`}>
                            {row.monthProfit >= 0 ? "+" : ""}{formatPrice(row.monthProfit)}
                          </span>
                        )}
                      </td>

                      {/* Cumulative Milk Profit (₹) */}
                      <td className="p-2 text-right">
                        {row.isBeforePurchase ? (
                          <span className="text-muted-foreground">-</span>
                        ) : (
                          <span className={`font-mono ${row.netCashflow >= 0 ? "text-green-600" : "text-red-600"}`}>
                            {row.netCashflow >= 0 ? "+" : ""}{formatPrice(row.netCashflow)}
                          </span>
                        )}
                      </td>

                      {/* Cumulative Profit (₹) = (price - purchase) + net cashflow */}
                      <td className="p-2 text-right">
                        {row.isBeforePurchase ? (
                          <span className="text-muted-foreground">-</span>
                        ) : (
                          <span className={`font-mono font-semibold ${row.netRoiRupees >= 0 ? "text-purple-600" : "text-red-600"}`}>
                            {row.netRoiRupees >= 0 ? "+" : ""}{formatPrice(row.netRoiRupees)}
                          </span>
                        )}
                      </td>
                      
                      {/* Risk-Adj ROI % */}
                      <td className="p-2 text-right">
                        {row.isBeforePurchase ? (
                          <span className="text-muted-foreground">-</span>
                        ) : (
                          <span
                            className="font-semibold"
                            style={{ color: row.roiColor }}
                          >
                            {row.riskAdjustedRoi >= 0 ? "+" : ""}{row.riskAdjustedRoi?.toFixed(1)}%
                          </span>
                        )}
                      </td>
                      
                      <td className="p-2 text-center">
                        <div className="flex justify-center gap-1">
                          {row.events?.map((event, j) => {
                            const config = EVENT_CONFIG[event];
                            const Icon = config?.icon || Info;
                            return (
                              <TooltipProvider key={j}>
                                <UITooltip>
                                  <TooltipTrigger>
                                    <Icon className="h-4 w-4" style={{ color: config?.color }} />
                                  </TooltipTrigger>
                                  <TooltipContent>
                                    <p className="text-xs">{config?.label}</p>
                                  </TooltipContent>
                                </UITooltip>
                              </TooltipProvider>
                            );
                          })}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Validation Note */}
            <div className="mt-3 p-3 bg-slate-50 rounded-lg border text-xs text-muted-foreground flex items-start gap-2">
              <CheckCircle className="h-4 w-4 text-green-600 mt-0.5" />
              <div>
                <p className="font-medium text-foreground">Data Validation</p>
                <p>
                  {hasInvestmentData 
                    ? "Yeh saare values aapki purchase date se nikale gaye hain. Trade gain + milk cashflow dono include hain."
                    : "Yeh table seedha pricing engine ki monthly simulation se aa rahi hai."
                  }
                </p>
              </div>
            </div>
          </CollapsibleContent>
        </Collapsible>
      </CardContent>
    </Card>
  );
};

export default MonthlyTrendVisualization;
