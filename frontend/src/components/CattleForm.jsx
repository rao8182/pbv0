import React, { useState, useEffect } from "react";
import axios from "axios";
import { toast } from "sonner";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Label } from "@/components/ui/label";
import { Progress } from "@/components/ui/progress";
import { ChevronRight, ChevronLeft, TrendingUp, Loader2 } from "lucide-react";
import { API } from "../App";

const FORM_STEPS = [
  {
    id: 1,
    field: "pashu_type",
    label: "Pashu Type",
    hinglish: "Pehle pashu ka type chunein",
    placeholder: "Pashu ka type select karein",
  },
  {
    id: 2,
    field: "breed",
    label: "Breed",
    hinglish: "Ab breed select karein",
    placeholder: "Breed select karein",
  },
  {
    id: 3,
    field: "byaat",
    label: "Byaat (Parity)",
    hinglish: "Kitni baar bachcha diya?",
    placeholder: "Byaat select karein",
  },
  {
    id: 4,
    field: "calf_status",
    label: "Calf Status",
    hinglish: "Bachcha ka status kya hai?",
    placeholder: "Calf status select karein",
  },
  {
    id: 5,
    field: "lactation_stage",
    label: "Lactation Stage",
    hinglish: "Doodh dene ki stage select karein",
    placeholder: "Lactation stage select karein",
  },
  {
    id: 6,
    field: "milk_capacity",
    label: "Milk Capacity",
    hinglish: "Roz kitna doodh deta hai?",
    placeholder: "Milk capacity select karein",
  },
  {
    id: 7,
    field: "pregnancy_status",
    label: "Pregnancy Status",
    hinglish: "Garbhwati hai ya nahi?",
    placeholder: "Pregnancy status select karein",
  },
];

const CattleForm = ({ onPrediction }) => {
  const [step, setStep] = useState(1);
  const [loading, setLoading] = useState(false);
  const [optionsLoading, setOptionsLoading] = useState(true);
  const [optionsError, setOptionsError] = useState("");
  const [options, setOptions] = useState(null);

  const [formData, setFormData] = useState({
    pashu_type: "",
    breed: "",
    byaat: "",
    calf_status: "",
    lactation_stage: "",
    milk_capacity: "",
    pregnancy_status: "",
  });

  useEffect(() => {
    fetchOptions();
  }, []);

  const fetchOptions = async () => {
    setOptionsLoading(true);
    setOptionsError("");
    try {
      const response = await axios.get(`${API}/cattle-options`);
      setOptions(response.data);
    } catch (error) {
      setOptionsError("Options load nahi ho paye.");
      toast.error("Options load nahi ho paye. Please retry karein.");
    } finally {
      setOptionsLoading(false);
    }
  };

  const handleChange = (field, value) => {
    setFormData((prev) => {
      const updated = { ...prev, [field]: value };
      // Reset breed when pashu type changes
      if (field === "pashu_type") {
        updated.breed = "";
      }
      return updated;
    });
  };

  const currentStep = FORM_STEPS[step - 1];
  const totalSteps = FORM_STEPS.length;

  const getStepOptions = (field) => {
    if (!options) return [];

    switch (field) {
      case "pashu_type":
        return options.pashu_types || [];
      case "breed":
        return formData.pashu_type ? options.breeds?.[formData.pashu_type] || [] : [];
      case "byaat":
        return options.byaats || [];
      case "calf_status":
        return options.calf_statuses || [];
      case "lactation_stage":
        return options.lactation_stages || [];
      case "milk_capacity":
        return options.milk_capacities || [];
      case "pregnancy_status":
        return options.pregnancy_statuses || [];
      default:
        return [];
    }
  };

  const getFieldTestId = (field) => {
    switch (field) {
      case "pashu_type":
        return "pashu-type-select";
      case "breed":
        return "breed-select";
      case "byaat":
        return "byaat-select";
      case "calf_status":
        return "calf-status-select";
      case "lactation_stage":
        return "lactation-stage-select";
      case "milk_capacity":
        return "milk-capacity-select";
      case "pregnancy_status":
        return "pregnancy-status-select";
      default:
        return `${field}-select`;
    }
  };

  const isStepReady = (stepConfig) => {
    if (!stepConfig) return false;
    if (stepConfig.field === "breed" && !formData.pashu_type) {
      return false;
    }
    return Boolean(formData[stepConfig.field]);
  };

  const handleSubmit = async () => {
    setLoading(true);
    try {
      // Use new ML-based predict-trend endpoint
      const response = await axios.post(`${API}/predict-trend`, {
        breed: formData.breed,
        byaat: formData.byaat,
        lactation_stage: formData.lactation_stage,
        milk_capacity: formData.milk_capacity,
        pregnancy_status: formData.pregnancy_status,
        calf_status: formData.calf_status
      });
      toast.success("ML-powered price trend ready hai!");
      onPrediction(formData, response.data);
    } catch (error) {
      toast.error(error.response?.data?.detail || "Prediction mein error aaya. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  const progress = (step / totalSteps) * 100;
  const currentFieldOptions = getStepOptions(currentStep.field);
  const isCurrentStepDisabled = currentStep.field === "breed" && !formData.pashu_type;
  const filledFields = Object.values(formData).filter(Boolean).length;
  const canGoNext = isStepReady(currentStep);

  if (optionsLoading) {
    return (
      <div className="min-h-screen gradient-hero flex items-center justify-center">
        <div className="text-center">
          <Loader2 className="h-12 w-12 animate-spin text-primary mx-auto mb-4" />
          <p className="text-lg text-muted-foreground">Loading options...</p>
        </div>
      </div>
    );
  }

  if (!options && optionsError) {
    return (
      <div className="min-h-screen gradient-hero flex items-center justify-center px-4">
        <Card className="w-full max-w-md card-shadow">
          <CardHeader>
            <CardTitle className="text-xl" style={{ fontFamily: "Merriweather, serif" }}>
              Data load nahi hua
            </CardTitle>
            <CardDescription>{optionsError} Internet ya backend check karke dubara try karein.</CardDescription>
          </CardHeader>
          <CardContent>
            <Button onClick={fetchOptions} className="w-full h-11 rounded-full">
              Retry
            </Button>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="min-h-screen gradient-hero py-6 px-4 pb-28">
      <div className="max-w-lg mx-auto">
        {/* Header */}
        <div className="text-center mb-6 animate-slide-up">
          <div className="inline-flex items-center gap-2 bg-white/80 rounded-full px-4 py-2 mb-4 shadow-sm">
            <TrendingUp className="h-5 w-5 text-secondary" />
            <span className="text-sm font-medium text-secondary">PashuBazaar Trends</span>
          </div>
          <h1 className="text-3xl md:text-4xl font-bold text-foreground mb-2" style={{ fontFamily: "Merriweather, serif" }}>
            Apne Pashu ki Keemat Jaanein
          </h1>
          <p className="text-sm md:text-base text-muted-foreground">
            7 simple sawalon ka jawab dein, phir clear buy/sell guidance paayein.
          </p>
        </div>

        {/* Progress */}
        <div className="mb-5 animate-slide-up delay-100">
          <div className="flex items-center justify-between mb-2 text-xs font-medium">
            <span className="text-primary">Step {step} of {totalSteps}</span>
            <span className="text-muted-foreground">{filledFields}/7 complete</span>
          </div>
          <Progress value={progress} className="h-2" />
        </div>

        {/* Current Question */}
        <Card className="card-shadow animate-slide-up delay-200">
          <CardHeader className="pb-3">
            <CardTitle className="text-xl leading-snug" style={{ fontFamily: "Merriweather, serif" }}>
              {currentStep.hinglish}
            </CardTitle>
            <CardDescription>{currentStep.label}</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor={currentStep.field} className="text-sm font-medium">
                {currentStep.label}
              </Label>
              <Select
                value={formData[currentStep.field]}
                onValueChange={(value) => handleChange(currentStep.field, value)}
                disabled={isCurrentStepDisabled}
              >
                <SelectTrigger id={currentStep.field} data-testid={getFieldTestId(currentStep.field)} className="h-12">
                  <SelectValue
                    placeholder={isCurrentStepDisabled ? "Pehle pashu type select karein" : currentStep.placeholder}
                  />
                </SelectTrigger>
                <SelectContent>
                  {currentFieldOptions.map((value) => (
                    <SelectItem key={value} value={value}>
                      {value}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="rounded-lg border bg-muted/30 p-3 text-xs text-muted-foreground">
              {isCurrentStepDisabled
                ? "Breed options dekhne ke liye pehle pashu type chunein."
                : "Tip: Sahi selection se price prediction zyada accurate hota hai."}
            </div>
          </CardContent>
        </Card>

        {/* Info Card */}
        <div className="mt-6 p-4 bg-accent/10 rounded-xl border border-accent/20 animate-slide-up delay-300">
          <p className="text-sm text-foreground">
            <span className="font-semibold text-accent">Pro Tip:</span> Sahi details daalein taaki accurate price prediction mil sake. Yeh data market research pe based hai.
          </p>
        </div>
      </div>

      {/* Sticky Mobile Navigation */}
      <div className="fixed inset-x-0 bottom-0 border-t bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/90">
        <div className="max-w-lg mx-auto px-4 py-3">
          <div className="flex items-center gap-3">
            <Button
              variant="outline"
              onClick={() => setStep((prev) => Math.max(prev - 1, 1))}
              disabled={step === 1 || loading}
              data-testid="prev-step-btn"
              className="h-11 rounded-full px-5"
            >
              <ChevronLeft className="h-4 w-4 mr-1" />
              Peeche
            </Button>

            {step < totalSteps ? (
              <Button
                onClick={() => setStep((prev) => Math.min(prev + 1, totalSteps))}
                disabled={!canGoNext || loading}
                data-testid="next-step-btn"
                className="h-11 flex-1 rounded-full bg-primary hover:bg-primary/90"
              >
                Aage
                <ChevronRight className="h-4 w-4 ml-1" />
              </Button>
            ) : (
              <Button
                onClick={handleSubmit}
                disabled={!canGoNext || loading}
                data-testid="submit-btn"
                className="h-11 flex-1 rounded-full bg-secondary hover:bg-secondary/90"
              >
                {loading ? (
                  <>
                    <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                    Loading...
                  </>
                ) : (
                  <>
                    <TrendingUp className="h-4 w-4 mr-2" />
                    Trend Dekhein
                  </>
                )}
              </Button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default CattleForm;
