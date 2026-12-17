from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
  status: str = Field(..., examples=["ok"])
  model_loaded: bool = Field(..., examples=[True])
  num_classes: int = Field(..., examples=[20])


class ClassProbability(BaseModel):
  class_name: str = Field(..., examples=["10_Lal_Aush"])
  probability: float = Field(..., ge=0.0, le=1.0, examples=[0.9401])


class PredictionResponse(BaseModel):
  filename: str = Field(..., examples=["LalAush_10_036.jpg"])
  predicted_class: str = Field(..., examples=["10_Lal_Aush"])
  confidence: float = Field(..., ge=0.0, le=1.0, examples=[0.9401])
  top_predictions: list[ClassProbability]