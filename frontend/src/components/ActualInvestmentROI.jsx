import React, { useState, useCallback } from "react";
import axios from "axios";
import { toast } from "sonner";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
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
  TrendingUp,
  TrendingDown,
  Calendar,
  IndianRupee,
  Calculator,
  Settings,
  Info,
  Sparkles,
  AlertTriangle,
  CheckCircle,
  Milk,
  Shield,
  PiggyBank,
  ChevronDown,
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

const formatDate = (dateStr) => {
  const date = new Date(dateStr);
  return date.toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
};

// Info Icon with Tooltip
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

const ActualInvestmentROI = ({ cattleDetails }) => {
  const [showInvestmentMode, setShowInvestmentMode] = useState(false);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [showAssumptions, setShowAssumptions] = useState(false);

  // Investment inputs
  const [purchaseDate, setPurchaseDate] = useState("");
  const [purchasePrice, setPurchasePrice] = useState("");

  // Editable assumptions
  const [assumptions, setAssumptions] = useState({
    milk_price_per_liter: 55,
    feed_cost_per_day: 250,
    vet_maintenance_monthly: 1500,
    peak_milk_capacity: 9,
  });

  const handleCalculateROI = useCallback(async () => {
    if (!purchaseDate || !purchasePrice) {
      toast.error("Purchase date aur price daalein");
      return;
    }

    setLoading(true);
    try {
      const response = await axios.post(`${API}/actual-investment-roi`, {
        ...cattleDetails,
        purchase_date: purchaseDate,
        purchase_price: parseInt(purchasePrice),
        ...assumptions,
      });

      if (response.data.error === "insufficient_data") {
        toast.warning(response.data.message);
        setResult(null);
      } else {
        setResult(response.data);
        toast.success("ROI analysis ready!");
      }
    } catch (error) {
      toast.error(error.response?.data?.detail || "ROI calculation failed");
      setResult(null);
    } finally {
      setLoading(false);
    }
  }, [purchaseDate, purchasePrice, assumptions, cattleDetails]);

  const handleAssumptionChange = (key, value) => {
    setAssumptions((prev) => ({
      ...prev,
      [key]: parseFloat(value) || 0,
    }));
  };

  // Get color based on ROI value
  const getROIColor = (value) => {
    if (value > 20) return "text-green-600";
    if (value > 10) return "text-lime-600";
    if (value > 0) return "text-yellow-600";
    return "text-red-600";
  };

  const getRiskBadgeColor = (level) => {
    if (level === "Low") return "bg-green-100 text-green-800 border-green-300";
    if (level === "Medium") return "bg-yellow-100 text-yellow-800 border-yellow-300";
    return "bg-red-100 text-red-800 border-red-300";
  };

  return (
    <Card className="card-shadow border-2 border-accent/20" data-testid="actual-investment-card">
      <CardHeader>
        <div className="flex items-center justify-between flex-wrap gap-4">
          <div>
            <CardTitle className="flex items-center gap-2" style={{ fontFamily: "Merriweather, serif" }}>
              <Calculator className="h-6 w-6 text-accent" />
              Actual Investment Mode
            </CardTitle>
            <CardDescription>
              Apne actual purchase details daalein aur live ROI track karein
            </CardDescription>
          </div>
          <div className="flex items-center gap-2">
            <Switch
              id="investment-mode"
              checked={showInvestmentMode}
              onCheckedChange={setShowInvestmentMode}
              data-testid="toggle-investment-mode"
            />
            <Label htmlFor="investment-mode" className="text-sm">
              {showInvestmentMode ? "Active" : "Inactive"}
            </Label>
          </div>
        </div>
      </CardHeader>

      {showInvestmentMode && (
        <CardContent className="space-y-6">
          {/* Input Section */}
          <div className="bg-gradient-to-r from-accent/5 to-accent/10 rounded-xl p-5 border border-accent/20">
            <h3 className="text-sm font-semibold text-foreground mb-4 flex items-center gap-2">
              <IndianRupee className="h-4 w-4" />
              Investment Details
            </h3>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {/* Purchase Date */}
              <div className="space-y-2">
                <Label htmlFor="purchase-date" className="text-sm font-medium flex items-center gap-1">
                  <Calendar className="h-4 w-4" />
                  Kab khareeda tha pashu?
                </Label>
                <Input
                  id="purchase-date"
                  type="date"
                  value={purchaseDate}
                  onChange={(e) => setPurchaseDate(e.target.value)}
                  max={new Date().toISOString().split("T")[0]}
                  className="h-12"
                  data-testid="purchase-date-input"
                />
              </div>

              {/* Purchase Price */}
              <div className="space-y-2">
                <Label htmlFor="purchase-price" className="text-sm font-medium flex items-center gap-1">
                  <IndianRupee className="h-4 w-4" />
                  Kitne mein khareeda tha? (₹)
                </Label>
                <Input
                  id="purchase-price"
                  type="number"
                  placeholder="e.g., 85000"
                  value={purchasePrice}
                  onChange={(e) => setPurchasePrice(e.target.value)}
                  className="h-12"
                  data-testid="purchase-price-input"
                />
              </div>
            </div>

            {/* Editable Assumptions */}
            <Collapsible open={showAssumptions} onOpenChange={setShowAssumptions} className="mt-4">
              <CollapsibleTrigger asChild>
                <Button variant="ghost" size="sm" className="text-muted-foreground">
                  <Settings className="h-4 w-4 mr-2" />
                  Edit Assumptions
                  <ChevronDown
                    className={`h-4 w-4 ml-2 transition-transform ${showAssumptions ? "rotate-180" : ""}`}
                  />
                </Button>
              </CollapsibleTrigger>
              <CollapsibleContent className="mt-4">
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3 p-4 bg-slate-50 rounded-lg border">
                  <div className="space-y-1">
                    <Label className="text-xs text-muted-foreground">Milk Price (₹/L)</Label>
                    <Input
                      type="number"
                      value={assumptions.milk_price_per_liter}
                      onChange={(e) => handleAssumptionChange("milk_price_per_liter", e.target.value)}
                      className="h-9"
                    />
                  </div>
                  <div className="space-y-1">
                    <Label className="text-xs text-muted-foreground">Feed Cost (₹/day)</Label>
                    <Input
                      type="number"
                      value={assumptions.feed_cost_per_day}
                      onChange={(e) => handleAssumptionChange("feed_cost_per_day", e.target.value)}
                      className="h-9"
                    />
                  </div>
                  <div className="space-y-1">
                    <Label className="text-xs text-muted-foreground">Vet/Maint (₹/month)</Label>
                    <Input
                      type="number"
                      value={assumptions.vet_maintenance_monthly}
                      onChange={(e) => handleAssumptionChange("vet_maintenance_monthly", e.target.value)}
                      className="h-9"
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
                    />
                  </div>
                </div>
              </CollapsibleContent>
            </Collapsible>

            {/* Calculate Button */}
            <Button
              onClick={handleCalculateROI}
              disabled={loading || !purchaseDate || !purchasePrice}
              className="w-full mt-4 h-12 bg-accent hover:bg-accent/90"
              data-testid="calculate-roi-btn"
            >
              {loading ? (
                <>
                  <Loader2 className="h-5 w-5 mr-2 animate-spin" />
                  Calculating...
                </>
              ) : (
                <>
                  <Calculator className="h-5 w-5 mr-2" />
                  Calculate My ROI
                </>
              )}
            </Button>
          </div>

          {/* Results Section */}
          {result && (
            <div className="space-y-5 animate-slide-up">
              {/* Investment Summary */}
              <div className="bg-slate-50 rounded-xl p-4 border">
                <h3 className="text-sm font-semibold text-slate-700 mb-3">Investment Summary</h3>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  <div>
                    <p className="text-xs text-muted-foreground">Purchase Date</p>
                    <p className="font-semibold">{formatDate(result.investment_summary.purchase_date)}</p>
                  </div>
                  <div>
                    <p className="text-xs text-muted-foreground">Purchase Price</p>
                    <p className="font-semibold">{formatPrice(result.investment_summary.purchase_price)}</p>
                  </div>
                  <div>
                    <p className="text-xs text-muted-foreground">Current Value</p>
                    <p className="font-semibold text-primary">
                      {formatPrice(result.investment_summary.current_estimated_price)}
                    </p>
                  </div>
                  <div>
                    <p className="text-xs text-muted-foreground">Holding Period</p>
                    <p className="font-semibold">
                      {result.investment_summary.holding_months} months ({result.investment_summary.holding_days} days)
                    </p>
                  </div>
                </div>
              </div>

              {/* 3-Layer ROI Summary */}
              <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
                {/* Capital ROI */}
                <div className="bg-blue-50 rounded-lg p-3 border border-blue-200">
                  <div className="flex items-center justify-between">
                    <p className="text-xs text-blue-700 font-medium flex items-center gap-1">
                      <TrendingUp className="h-3 w-3" />
                      Capital ROI
                    </p>
                    <InfoTooltip content="Price appreciation since purchase" />
                  </div>
                  <p className={`text-2xl font-bold mt-1 ${getROIColor(result.capital_roi.capital_roi_percent)}`}>
                    {result.capital_roi.capital_roi_percent > 0 ? "+" : ""}
                    {result.capital_roi.capital_roi_percent}%
                  </p>
                  <p className="text-xs text-blue-600">{formatPrice(result.capital_roi.capital_gain)} gain</p>
                </div>

                {/* Cashflow ROI */}
                <div className="bg-green-50 rounded-lg p-3 border border-green-200">
                  <div className="flex items-center justify-between">
                    <p className="text-xs text-green-700 font-medium flex items-center gap-1">
                      <Milk className="h-3 w-3" />
                      Cashflow ROI
                    </p>
                    <InfoTooltip content="Milk revenue minus operating costs" />
                  </div>
                  <p className={`text-2xl font-bold mt-1 ${getROIColor(result.cashflow_roi.cashflow_roi_percent)}`}>
                    {result.cashflow_roi.cashflow_roi_percent > 0 ? "+" : ""}
                    {result.cashflow_roi.cashflow_roi_percent}%
                  </p>
                  <p className="text-xs text-green-600">{formatPrice(result.cashflow_roi.net_cashflow)} net</p>
                </div>

                {/* Combined ROI */}
                <div className="bg-purple-50 rounded-lg p-3 border border-purple-200">
                  <div className="flex items-center justify-between">
                    <p className="text-xs text-purple-700 font-medium flex items-center gap-1">
                      <PiggyBank className="h-3 w-3" />
                      Combined ROI
                    </p>
                    <InfoTooltip content="Capital + Cashflow ROI" />
                  </div>
                  <p className={`text-2xl font-bold mt-1 ${getROIColor(result.risk_adjusted.combined_roi)}`}>
                    {result.risk_adjusted.combined_roi > 0 ? "+" : ""}
                    {result.risk_adjusted.combined_roi}%
                  </p>
                </div>

                {/* Risk-Adjusted ROI */}
                <div className="bg-orange-50 rounded-lg p-3 border border-orange-200">
                  <div className="flex items-center justify-between">
                    <p className="text-xs text-orange-700 font-medium flex items-center gap-1">
                      <Shield className="h-3 w-3" />
                      Risk-Adj ROI
                    </p>
                    <InfoTooltip content="Combined ROI adjusted for biological risks" />
                  </div>
                  <p className={`text-2xl font-bold mt-1 ${getROIColor(result.risk_adjusted.risk_adjusted_roi)}`}>
                    {result.risk_adjusted.risk_adjusted_roi > 0 ? "+" : ""}
                    {result.risk_adjusted.risk_adjusted_roi}%
                  </p>
                </div>

                {/* Risk Level */}
                <div
                  className={`rounded-lg p-3 border ${
                    result.risk_adjusted.risk_level === "Low"
                      ? "bg-emerald-50 border-emerald-200"
                      : result.risk_adjusted.risk_level === "Medium"
                      ? "bg-yellow-50 border-yellow-200"
                      : "bg-red-50 border-red-200"
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <p
                      className={`text-xs font-medium flex items-center gap-1 ${
                        result.risk_adjusted.risk_level === "Low"
                          ? "text-emerald-700"
                          : result.risk_adjusted.risk_level === "Medium"
                          ? "text-yellow-700"
                          : "text-red-700"
                      }`}
                    >
                      <AlertTriangle className="h-3 w-3" />
                      Risk Level
                    </p>
                  </div>
                  <p
                    className={`text-2xl font-bold mt-1 ${
                      result.risk_adjusted.risk_level === "Low"
                        ? "text-emerald-800"
                        : result.risk_adjusted.risk_level === "Medium"
                        ? "text-yellow-800"
                        : "text-red-800"
                    }`}
                  >
                    {result.risk_adjusted.risk_level}
                  </p>
                </div>
              </div>

              {/* Cashflow Breakdown */}
              <div className="bg-slate-50 rounded-lg p-4 border">
                <h3 className="text-sm font-semibold text-slate-700 mb-3">Cashflow Breakdown</h3>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                  <div>
                    <p className="text-muted-foreground">Total Milk Revenue</p>
                    <p className="font-bold text-green-600">+{formatPrice(result.cashflow_roi.total_milk_revenue)}</p>
                  </div>
                  <div>
                    <p className="text-muted-foreground">Total Operating Cost</p>
                    <p className="font-bold text-red-600">-{formatPrice(result.cashflow_roi.total_operating_cost)}</p>
                  </div>
                  <div>
                    <p className="text-muted-foreground">Lactating Days</p>
                    <p className="font-semibold">{result.cashflow_roi.lactating_days} days</p>
                  </div>
                  <div>
                    <p className="text-muted-foreground">Dry Days</p>
                    <p className="font-semibold">{result.cashflow_roi.dry_days} days</p>
                  </div>
                </div>
              </div>

              {/* Strategy Badge */}
              <div
                className={`rounded-lg p-4 ${
                  result.strategy.type === "Balanced Strategy" || result.strategy.type === "Short-Term Flip"
                    ? "bg-green-50 border border-green-300"
                    : result.strategy.type === "Milk Yield Strategy"
                    ? "bg-blue-50 border border-blue-300"
                    : "bg-yellow-50 border border-yellow-300"
                }`}
              >
                <div className="flex items-center gap-3">
                  {result.risk_adjusted.risk_adjusted_roi > 15 ? (
                    <CheckCircle className="h-6 w-6 text-green-600" />
                  ) : result.risk_adjusted.risk_adjusted_roi > 0 ? (
                    <TrendingUp className="h-6 w-6 text-blue-600" />
                  ) : (
                    <TrendingDown className="h-6 w-6 text-yellow-600" />
                  )}
                  <div>
                    <p className="font-semibold">{result.strategy.type}</p>
                    <p className="text-sm text-muted-foreground">{result.strategy.description}</p>
                  </div>
                  <Badge className={`ml-auto ${getRiskBadgeColor(result.risk_adjusted.risk_level)}`}>
                    {result.risk_adjusted.risk_level} Risk
                  </Badge>
                </div>
              </div>

              {/* Smart Insights */}
              {result.insights && result.insights.length > 0 && (
                <div className="bg-accent/5 rounded-lg p-4 border border-accent/20">
                  <div className="flex items-center gap-2 mb-3">
                    <Sparkles className="h-5 w-5 text-accent" />
                    <h3 className="font-semibold">Smart Insights</h3>
                  </div>
                  <div className="space-y-2">
                    {result.insights.map((insight, i) => (
                      <p key={i} className="text-sm text-foreground">
                        • {insight}
                      </p>
                    ))}
                  </div>
                </div>
              )}

              {/* AI Explanation */}
              <Card className="border-l-4 border-l-accent">
                <CardHeader className="pb-2">
                  <div className="flex items-center gap-2">
                    <div className="p-2 bg-accent/20 rounded-full">
                      <Sparkles className="h-5 w-5 text-accent" />
                    </div>
                    <CardTitle className="text-lg">AI Expert Ki Salah - Your Investment</CardTitle>
                  </div>
                </CardHeader>
                <CardContent>
                  <div className="bg-accent/5 rounded-xl p-5 border border-accent/20">
                    <p
                      className="text-foreground leading-relaxed whitespace-pre-line text-sm"
                      data-testid="actual-investment-ai-text"
                    >
                      {result.ai_explanation}
                    </p>
                  </div>
                </CardContent>
              </Card>

              {/* Monthly Breakdown (Collapsible) */}
              {result.cashflow_roi.monthly_breakdown && result.cashflow_roi.monthly_breakdown.length > 0 && (
                <Collapsible>
                  <CollapsibleTrigger asChild>
                    <Button variant="outline" className="w-full">
                      <ChevronDown className="h-4 w-4 mr-2" />
                      View Monthly Breakdown ({result.cashflow_roi.monthly_breakdown.length} months)
                    </Button>
                  </CollapsibleTrigger>
                  <CollapsibleContent className="mt-4">
                    <div className="overflow-x-auto">
                      <table className="w-full text-sm border rounded-lg overflow-hidden">
                        <thead className="bg-slate-100">
                          <tr>
                            <th className="p-2 text-left">Month</th>
                            <th className="p-2 text-right">Milk (L)</th>
                            <th className="p-2 text-right">Revenue</th>
                            <th className="p-2 text-right">Cost</th>
                            <th className="p-2 text-right">Net</th>
                            <th className="p-2 text-center">Status</th>
                          </tr>
                        </thead>
                        <tbody>
                          {result.cashflow_roi.monthly_breakdown.map((month, i) => (
                            <tr key={i} className="border-t">
                              <td className="p-2">{month.calendar_month}</td>
                              <td className="p-2 text-right">{month.milk_produced_liters}</td>
                              <td className="p-2 text-right text-green-600">{formatPrice(month.milk_revenue)}</td>
                              <td className="p-2 text-right text-red-600">{formatPrice(month.operating_cost)}</td>
                              <td
                                className={`p-2 text-right font-semibold ${
                                  month.net_cashflow >= 0 ? "text-green-600" : "text-red-600"
                                }`}
                              >
                                {formatPrice(month.net_cashflow)}
                              </td>
                              <td className="p-2 text-center">
                                {month.is_dry_period ? (
                                  <Badge variant="outline" className="text-xs">
                                    Dry
                                  </Badge>
                                ) : (
                                  <Badge variant="outline" className="text-xs bg-green-50 text-green-700">
                                    Lactating
                                  </Badge>
                                )}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </CollapsibleContent>
                </Collapsible>
              )}
            </div>
          )}
        </CardContent>
      )}
    </Card>
  );
};

export default ActualInvestmentROI;
