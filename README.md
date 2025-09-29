# LLM Knowledge Extractor

A FastAPI-based service that analyzes text using OpenAI's GPT to generate summaries and extract structured metadata, with local keyword extraction using NLTK.

## Setup Instructions

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure OpenAI API Key
Create a `.env` file with your OpenAI API key:
```
OPENAI_API_KEY=your_api_key_here
```

### 3. Run the Application
```bash
python main.py
```
The API will be available at `http://localhost:8000`

### 4. API Documentation
Visit `http://localhost:8000/docs` for interactive API documentation

## API Endpoints

### POST /analyze
Analyzes text and returns summary with metadata. Supports both single text and batch processing:

**Single text:**
```bash
curl -X POST "http://localhost:8000/analyze" \
  -H "Content-Type: application/json" \
  -d '{"text": "Your text here..."}'
```

**Batch processing (up to 10 texts):**
```bash
curl -X POST "http://localhost:8000/analyze" \
  -H "Content-Type: application/json" \
  -d '{"texts": ["Text 1", "Text 2", "Text 3"]}'
```

**Single Response:**
```json
{
  "id": "uuid",
  "summary": "1-2 sentence summary",
  "metadata": {
    "title": "Extracted title",
    "topics": ["topic1", "topic2", "topic3"],
    "sentiment": "positive|neutral|negative",
    "keywords": ["noun1", "noun2", "noun3"]
  },
  "created_at": "2024-01-01T00:00:00"
}
```

**Batch Response:**
```json
{
  "results": [/* array of analysis responses */],
  "total": 3,
  "successful": 2,
  "failed": 1
}
```

### GET /search?topic=xyz
Search analyses by topic or keyword:
```bash
curl "http://localhost:8000/search?topic=python"
```

## Docker Deployment

### Using Docker Compose (Recommended)
```bash
# Set your OpenAI API key
export OPENAI_API_KEY=your_api_key_here

# Build and run
docker-compose up --build
```

### Using Docker directly
```bash
# Build the image
docker build -t llm-knowledge-extractor .

# Run the container
docker run -p 8000:8000 \
  -e OPENAI_API_KEY=your_api_key_here \
  llm-knowledge-extractor
```

## Running Tests
```bash
pytest test_app.py -v
```

## Design Choices

**Architecture**: Modular design with separate services for LLM integration, keyword extraction, and database operations. This separation allows for easy testing and future scalability.

**FastAPI Framework**: Chosen for automatic validation, async support, and built-in API documentation, enabling rapid development while maintaining production-ready features.

**Local Keyword Extraction**: NLTK-based noun extraction ensures keywords are derived from actual text frequency rather than LLM interpretation, providing more accurate content-based keywords.

**Error Handling**: Graceful degradation when OpenAI API fails, with fallback responses ensuring the service remains operational even during API outages.

**SQLite Database**: Zero-configuration database perfect for prototypes, with SQLAlchemy ORM providing easy migration path to production databases like PostgreSQL.

## Production Optimization Notes

### Current Implementation vs Production-Ready Solutions

#### 1. **Search Functionality**
**Current (Prototype):**
- In-memory filtering after loading all records
- Simple substring matching in topics/keywords
- O(n) complexity, acceptable for <1000 records

**Production Optimization:**
```python
# SQL-level filtering with indexes
db.query(Analysis).filter(
    or_(
        Analysis.topics.contains(search_term),
        Analysis.keywords.contains(search_term)
    )
).all()

# Or use PostgreSQL full-text search
@@ CREATE INDEX idx_fts ON analyses USING gin(to_tsvector('english', topics || keywords));
```
- Elasticsearch/Solr for advanced features (fuzzy matching, relevance scoring)
- Vector embeddings for semantic search
- Redis caching for frequent searches

#### 2. **Batch Processing**
**Current (Prototype):**
- Sequential processing (safe but slow)
- Limited to 10 texts to prevent timeouts
- ~2-3 seconds per text

**Production Optimization:**
```python
# Async parallel processing
async def batch_analyze_parallel(texts: List[str]):
    async with asyncio.TaskGroup() as tg:
        tasks = [tg.create_task(analyze_text(text)) for text in texts]
    return await asyncio.gather(*tasks)
```
- Celery/RQ for background job processing
- Message queues (RabbitMQ/Kafka) for large batches
- Rate limiting and retry logic for API failures
- WebSockets/SSE for real-time progress updates

#### 3. **Database Design**
**Current (Prototype):**
- SQLite with JSON columns for arrays
- Single table, no indexes
- Synchronous commits

**Production Optimization:**
- PostgreSQL with proper indexing
- Separate tables for topics/keywords (many-to-many)
- Connection pooling and async SQLAlchemy
- Read replicas for search queries

#### 4. **API Performance**
**Current (Prototype):**
- Synchronous request handling
- No caching layer
- Direct LLM API calls

**Production Optimization:**
- Redis caching for identical texts
- CDN for static responses
- API Gateway with rate limiting
- Circuit breakers for external API failures
- Request queuing for high load

#### 5. **Scalability Considerations**
**For 10K+ requests/day:**
- Horizontal scaling with Kubernetes
- Load balancer with health checks
- Distributed caching with Redis Cluster
- Database sharding by date/user
- Observability: Prometheus + Grafana

## Trade-offs Due to Time Constraints

- **Simplified search**: In-memory filtering is sufficient for prototype but would use SQL/Elasticsearch in production
- **Basic sentiment analysis**: Relies solely on LLM; production would add fallback sentiment libraries
- **No authentication**: Would add OAuth2/JWT for production API security
- **No caching**: Production would cache LLM responses to reduce costs (~40% savings)
- **Sequential batch processing**: Acceptable for 10 items, production would use async/parallel processing

## Optional Features Completed
- ✅ Basic unit and integration tests
- ✅ Robust error handling for empty input and API failures  
- ✅ **Containerization with Docker**
- ✅ **Batch processing support (up to 10 texts)**
- ✅ Clean modular architecture ready for production