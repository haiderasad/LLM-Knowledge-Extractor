import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import os
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from main import app
from database import Base, get_db
from keyword_extractor import extract_keywords

engine = create_engine("sqlite:///./test.db", connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

class TestAPI:
    
    def test_health_check(self):
        response = client.get("/health")
        assert response.status_code == 200
        assert "status" in response.json()
    
    def test_analyze_valid_text(self):
        text = "Artificial intelligence is transforming the technology industry. Machine learning models are becoming more sophisticated. The future of AI looks promising."
        response = client.post("/analyze", json={"text": text})
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert "summary" in data
        assert "metadata" in data
        assert "created_at" in data
    
    def test_analyze_empty_text(self):
        response = client.post("/analyze", json={"text": ""})
        assert response.status_code == 422  # Pydantic validation error
        assert "at least 1 character" in str(response.json())
    
    def test_analyze_whitespace_only(self):
        response = client.post("/analyze", json={"text": "   \n\t  "})
        assert response.status_code == 400
    
    def test_search_with_results(self):
        text = "Python programming is essential for data science and machine learning."
        client.post("/analyze", json={"text": text})
        
        response = client.get("/search?topic=python")
        assert response.status_code == 200
        assert isinstance(response.json(), list)
    
    def test_search_no_results(self):
        response = client.get("/search?topic=nonexistenttopic123")
        assert response.status_code == 200
        assert response.json() == []
    
    def test_search_missing_param(self):
        response = client.get("/search")
        assert response.status_code == 422

class TestKeywordExtraction:
    
    def test_extract_keywords_normal_text(self):
        text = "The Python programming language is great for data analysis and machine learning applications."
        keywords = extract_keywords(text, 3)
        assert isinstance(keywords, list)
        assert len(keywords) <= 3
        assert all(isinstance(k, str) for k in keywords)
    
    def test_extract_keywords_empty_text(self):
        keywords = extract_keywords("", 3)
        assert keywords == []
    
    def test_extract_keywords_short_text(self):
        text = "AI ML"
        keywords = extract_keywords(text, 3)
        assert isinstance(keywords, list)
        assert len(keywords) <= 2

if __name__ == "__main__":
    pytest.main([__file__, "-v"])