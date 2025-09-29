from pydantic import BaseModel, Field, model_validator
from typing import List, Optional, Union
from datetime import datetime

class TextInput(BaseModel):
    text: Optional[str] = Field(None, description="Single text to analyze")
    texts: Optional[List[str]] = Field(None, min_items=1, max_items=10, description="List of texts to analyze (max 10)")
    
    @model_validator(mode='before')
    @classmethod
    def validate_input(cls, values):
        if isinstance(values, dict):
            text = values.get('text')
            texts = values.get('texts')
            
            if text is None and texts is None:
                raise ValueError("Either 'text' or 'texts' must be provided")
            if text is not None and texts is not None:
                raise ValueError("Provide either 'text' or 'texts', not both")
            if text is not None and len(text.strip()) == 0:
                raise ValueError("Text cannot be empty")
        return values

class AnalysisMetadata(BaseModel):
    title: Optional[str] = None
    topics: List[str] = Field(default_factory=list, max_items=3)
    sentiment: str = Field(..., pattern="^(positive|neutral|negative)$")
    keywords: List[str] = Field(default_factory=list, max_items=3)

class AnalysisResponse(BaseModel):
    id: str
    summary: str
    metadata: AnalysisMetadata
    created_at: datetime
    
class BatchAnalysisResponse(BaseModel):
    results: List[AnalysisResponse]
    total: int
    successful: int
    failed: int
    
class SearchQuery(BaseModel):
    topic: str = Field(..., min_length=1)