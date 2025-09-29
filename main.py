from fastapi import FastAPI, HTTPException, Depends, Query
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy import or_
import uuid
from typing import List, Optional

from database import init_db, get_db, Analysis
from models import TextInput, AnalysisResponse, BatchAnalysisResponse, AnalysisMetadata
from llm_service import LLMService
from keyword_extractor import extract_keywords
from typing import Union

app = FastAPI(title="LLM Knowledge Extractor", version="1.0.0")

llm_service = None

@app.on_event("startup")
async def startup_event():
    init_db()
    global llm_service
    try:
        llm_service = LLMService()
    except ValueError as e:
        print(f"Warning: {e}. API will run with limited functionality.")

@app.post("/analyze", response_model=Union[AnalysisResponse, BatchAnalysisResponse])
async def analyze_text(text_input: TextInput, db: Session = Depends(get_db)):
    """
    Analyze text(s) to generate summary and extract structured metadata.
    Supports both single text and batch processing (up to 10 texts).
    Handles empty input and LLM API failures gracefully.
    
    Single text: {"text": "your text here"}
    Batch: {"texts": ["text1", "text2", "text3"]}
    """
    
    def process_single_text(text: str) -> AnalysisResponse:
        text = text.strip()
        
        if not text:
            raise HTTPException(status_code=400, detail="Empty input text provided")
        
        try:
            if llm_service:
                llm_result = llm_service.analyze_text(text)
            else:
                llm_result = {
                    "summary": "LLM service unavailable. This is a placeholder summary.",
                    "title": "Untitled",
                    "topics": ["unavailable"],
                    "sentiment": "neutral"
                }
        except Exception as e:
            llm_result = {
                "summary": f"Analysis failed: {str(e)[:100]}",
                "title": "Analysis Error",
                "topics": ["error"],
                "sentiment": "neutral"
            }
        
        keywords = extract_keywords(text, 3)
        analysis_id = str(uuid.uuid4())
        
        db_analysis = Analysis(
            id=analysis_id,
            text=text[:5000],
            summary=llm_result.get("summary", "No summary available"),
            title=llm_result.get("title"),
            topics=llm_result.get("topics", []),
            sentiment=llm_result.get("sentiment", "neutral"),
            keywords=keywords
        )
        
        db.add(db_analysis)
        db.commit()
        db.refresh(db_analysis)
        
        metadata = AnalysisMetadata(
            title=db_analysis.title,
            topics=db_analysis.topics or [],
            sentiment=db_analysis.sentiment,
            keywords=db_analysis.keywords or []
        )
        
        return AnalysisResponse(
            id=db_analysis.id,
            summary=db_analysis.summary,
            metadata=metadata,
            created_at=db_analysis.created_at
        )
    
    # Single text processing
    if text_input.text:
        return process_single_text(text_input.text)
    
    # Batch processing
    elif text_input.texts:
        results = []
        failed_count = 0
        
        for text in text_input.texts:
            try:
                if text.strip():
                    result = process_single_text(text)
                    results.append(result)
                else:
                    failed_count += 1
            except Exception:
                failed_count += 1
        
        return BatchAnalysisResponse(
            results=results,
            total=len(text_input.texts),
            successful=len(results),
            failed=failed_count
        )

@app.get("/search", response_model=List[AnalysisResponse])
async def search_analyses(
    topic: str = Query(..., min_length=1, description="Topic to search for"),
    db: Session = Depends(get_db)
):
    """
    Search for stored analyses by topic.
    Returns all analyses where the search term appears in topics.
    """
    search_term = topic.lower()
    
    analyses = db.query(Analysis).all()
    
    matching_analyses = []
    for analysis in analyses:
        topics_match = any(search_term in t.lower() for t in (analysis.topics or []))
        
        if topics_match:
            metadata = AnalysisMetadata(
                title=analysis.title,
                topics=analysis.topics or [],
                sentiment=analysis.sentiment,
                keywords=analysis.keywords or []
            )
            
            matching_analyses.append(AnalysisResponse(
                id=analysis.id,
                summary=analysis.summary,
                metadata=metadata,
                created_at=analysis.created_at
            ))
    
    return matching_analyses

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "llm_service": "available" if llm_service else "unavailable"
    }

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content={"detail": f"Internal server error: {str(exc)[:200]}"}
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)