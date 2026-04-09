# Foundry — Backend

> Where raw ideas become fundable startups. Production-grade AI backend that validates startup ideas through structured analysis, feasibility scoring, and automated pitch deck generation.

---

## System Overview

### How It Works

The system follows a **sequential pipeline** architecture. Each idea progresses through six stages, with each stage persisting its results before the next can execute:

```
Submit Idea → Generate Questions → Submit Answers → Deep Analysis → Score → Pitch Deck
```

**Stage 1 – Idea Submission**: The founder submits a raw idea description. The system stores it in MongoDB and returns an `idea_id` that tracks all subsequent operations.

**Stage 2 – Question Generation**: A LangChain chain feeds the idea into an expert-advisor prompt. The LLM generates 8–10 targeted validation questions spanning market, revenue, moat, feasibility, GTM, and execution risk.

**Stage 3 – Answer Submission**: The founder answers the generated questions. These answers provide the context that makes the downstream analysis specific rather than generic.

**Stage 4 – Deep Analysis**: Three LangChain chains run **in parallel** (using `asyncio.gather`):
- **Market Analysis** – TAM/SAM/SOM sizing, trends, segments, timing
- **Competitor Analysis** – direct/indirect competitors, moats, differentiation
- **Risk Analysis** – categorised risks with severity, likelihood, and mitigations

**Stage 5 – Feasibility Scoring**: A scoring chain takes the idea + full analysis and produces a 0–100 score with a weighted breakdown across six dimensions (market opportunity, technical feasibility, business model, competitive position, team execution, timing).

**Stage 6 – Pitch Deck Generation**: A creative LLM chain generates copy for 10 investor slides. `python-pptx` renders them into a styled `.pptx` file with a dark navy theme, accent colors, and speaker notes.

---

## Architecture Decisions

| Decision | Rationale |
|---|---|
| **FastAPI** | Async-native, auto-generates OpenAPI docs, Pydantic validation built in |
| **LangChain** | Composable chains, provider-agnostic, structured prompt management |
| **Groq/OpenAI abstraction** | Single `get_llm()` factory – swap providers via `.env` with zero code changes |
| **MongoDB (Motor)** | Schema-flexible for evolving idea documents, async driver for non-blocking I/O |
| **ChromaDB** | Local vector store for semantic search on past ideas (extensible) |
| **JWT auth** | Stateless, lightweight – suitable for API-first products |
| **python-pptx** | Server-side PPTX generation without external services |

---

## Quick Start

### Prerequisites

- Python 3.11+
- MongoDB 6+ (local or Atlas)
- A Groq or OpenAI API key

### 1. Clone & install

```bash
cd ai_validator_backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env with your API keys and MongoDB URI
```

### 3. Start MongoDB

```bash
# Option A: Local
mongod --dbpath ./data

# Option B: Docker
docker run -d -p 27017:27017 --name idea_mongo mongo:7
```

### 4. Run the server

```bash
uvicorn main:app --reload --port 8000
```

### 5. Open docs

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- Health check: http://localhost:8000/health

### Docker Compose (alternative)

```bash
docker-compose up --build
```

This starts both MongoDB and the API server.

---

## Project Structure

```
ai_validator_backend/
│
├── main.py                    # App entry point, lifespan, middleware, exception handlers
│
├── config/
│   ├── settings.py            # Pydantic Settings – all env vars centralised
│   └── db.py                  # Motor async MongoDB connection manager
│
├── routes/
│   ├── idea_routes.py         # /idea, /generate-questions, /submit-answers
│   └── analysis_routes.py     # /analyze, /score, /generate-pitch, /auth/token
│
├── services/
│   ├── idea_service.py        # Idea CRUD business logic
│   ├── question_service.py    # LangChain question generation
│   ├── analysis_service.py    # Parallel market/competitor/risk analysis
│   ├── scoring_service.py     # Weighted feasibility scoring
│   └── pitch_service.py       # LLM content → python-pptx rendering
│
├── models/
│   ├── idea_model.py          # Request/response Pydantic schemas
│   └── response_model.py      # Generic API envelope, error, auth models
│
├── utils/
│   ├── llm.py                 # LLM factory (Groq/OpenAI abstraction)
│   ├── prompts.py             # All LangChain prompt templates
│   └── auth.py                # JWT creation, verification, FastAPI dependency
│
├── database/
│   └── mongo.py               # IdeaRepository – all MongoDB operations
│
├── generated_decks/           # Output directory for .pptx files
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example
└── .gitignore
```

---

## API Reference

### Authentication

All endpoints optionally accept a Bearer token. Without a token, requests proceed as `anonymous`.

```
POST /api/v1/auth/token
```

**Request:**
```json
{ "username": "founder", "password": "any-password" }
```

**Response:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "expires_in": 86400
}
```

Use the token in subsequent requests:
```
Authorization: Bearer eyJhbGciOiJIUzI1NiIs...
```

---

### Stage 1: Submit Idea

```
POST /api/v1/idea
```

**Request:**
```json
{
  "idea": "An AI platform that matches freelancers with micro-projects based on skill gaps to help them upskill while earning."
}
```

**Response (201):**
```json
{
  "idea_id": "6651a2f3c4b5d6e7f8a9b0c1",
  "message": "Idea submitted successfully"
}
```

---

### Stage 2: Generate Questions

```
POST /api/v1/generate-questions
```

**Request:**
```json
{ "idea_id": "6651a2f3c4b5d6e7f8a9b0c1" }
```

**Response:**
```json
{
  "idea_id": "6651a2f3c4b5d6e7f8a9b0c1",
  "questions": [
    "Who is your primary target customer – the freelancer seeking upskilling or the company posting micro-projects?",
    "What is the average ticket size for a micro-project, and what commission model do you plan to use?",
    "How will you assess and verify the skill gaps of freelancers on the platform?",
    "..."
  ]
}
```

---

### Stage 3: Submit Answers

```
POST /api/v1/submit-answers
```

**Request:**
```json
{
  "idea_id": "6651a2f3c4b5d6e7f8a9b0c1",
  "answers": [
    {
      "question": "Who is your primary target customer?",
      "answer": "Early-career freelancers (0-3 years) in tech who want to build portfolio projects while earning."
    },
    {
      "question": "What is the average ticket size?",
      "answer": "$50-200 per micro-project with a 15% platform commission."
    }
  ]
}
```

**Response:**
```json
{
  "success": true,
  "message": "Answers submitted successfully",
  "data": { "count": 2 }
}
```

---

### Stage 4: Deep Analysis

```
POST /api/v1/analyze
```

**Request:**
```json
{ "idea_id": "6651a2f3c4b5d6e7f8a9b0c1" }
```

**Response:**
```json
{
  "success": true,
  "data": {
    "market_analysis": {
      "market_size": {
        "tam": "$50B global freelancing market",
        "sam": "$8B tech freelancing segment",
        "som": "$200M early-career tech freelancers in US/EU"
      },
      "market_trends": ["Rise of micro-credentialing", "..."],
      "target_segments": [{ "segment": "Junior developers", "..." }]
    },
    "competitor_analysis": {
      "direct_competitors": [{ "name": "Fiverr", "..." }],
      "competitive_advantages": ["Skill-gap matching algorithm", "..."]
    },
    "risk_analysis": {
      "risks": [{ "category": "Market", "severity": "High", "..." }],
      "overall_risk_level": "Medium"
    }
  }
}
```

---

### Stage 5: Feasibility Score

```
POST /api/v1/score
```

**Request:**
```json
{ "idea_id": "6651a2f3c4b5d6e7f8a9b0c1" }
```

**Response:**
```json
{
  "success": true,
  "data": {
    "feasibility_score": 72.5,
    "breakdown": {
      "market_opportunity": { "score": 80, "weight": 0.25, "rationale": "..." },
      "technical_feasibility": { "score": 70, "weight": 0.20, "rationale": "..." },
      "business_model": { "score": 65, "weight": 0.20, "rationale": "..." },
      "competitive_position": { "score": 72, "weight": 0.15, "rationale": "..." },
      "team_execution": { "score": 60, "weight": 0.10, "rationale": "..." },
      "timing_and_trends": { "score": 85, "weight": 0.10, "rationale": "..." }
    },
    "verdict": "Promising",
    "recommendation": "Validate with 50 early-career freelancers before building matching algorithm."
  }
}
```

---

### Stage 6: Generate Pitch Deck

```
POST /api/v1/generate-pitch
```

**Request:**
```json
{ "idea_id": "6651a2f3c4b5d6e7f8a9b0c1" }
```

**Response:**
```json
{
  "idea_id": "6651a2f3c4b5d6e7f8a9b0c1",
  "download_path": "/api/v1/download-pitch/6651a2f3c4b5d6e7f8a9b0c1",
  "message": "Pitch deck generated successfully"
}
```

**Download the file:**
```
GET /api/v1/download-pitch/6651a2f3c4b5d6e7f8a9b0c1
```

Returns the `.pptx` file directly.

---

### Utility Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | Service info |
| GET | `/health` | Health check (DB status, version, env) |
| GET | `/api/v1/idea/{idea_id}` | Get full idea document |
| GET | `/api/v1/ideas` | List all ideas for authenticated user |
| GET | `/docs` | Swagger UI (auto-generated) |
| GET | `/redoc` | ReDoc documentation |

---

## MongoDB Document Schema

Each idea is stored as a single document that grows as it progresses through stages:

```json
{
  "_id": "ObjectId",
  "idea": "The raw idea description",
  "user_id": "anonymous | jwt-subject",
  "questions": ["Q1", "Q2", "..."],
  "answers": [
    { "question": "Q1", "answer": "A1" }
  ],
  "analysis": {
    "market_analysis": { "..." },
    "competitor_analysis": { "..." },
    "risk_analysis": { "..." }
  },
  "score": {
    "feasibility_score": 72.5,
    "breakdown": { "..." },
    "verdict": "Promising",
    "recommendation": "..."
  },
  "pitch_path": "./generated_decks/pitch_deck_6651a2f3.pptx",
  "status": "submitted | questions_generated | answers_submitted | analyzed | scored | pitch_generated",
  "created_at": "2025-01-15T10:30:00Z",
  "updated_at": "2025-01-15T10:35:00Z"
}
```

**Indexes:** `created_at` (sort), `user_id` (filter).

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `LLM_PROVIDER` | `groq` | `groq` or `openai` |
| `GROQ_API_KEY` | – | Your Groq API key |
| `GROQ_MODEL` | `llama-3.3-70b-versatile` | Groq model identifier |
| `OPENAI_API_KEY` | – | Your OpenAI API key |
| `OPENAI_MODEL` | `gpt-4o` | OpenAI model identifier |
| `MONGO_URI` | `mongodb://localhost:27017` | MongoDB connection string |
| `MONGO_DB_NAME` | `foundry` | Database name |
| `JWT_SECRET_KEY` | `change-me` | JWT signing key |
| `JWT_EXPIRATION_MINUTES` | `1440` | Token lifetime (24h) |
| `CORS_ORIGINS` | `["http://localhost:3000"]` | Allowed origins (JSON array) |
| `APP_ENV` | `development` | `development` or `production` |
| `APP_PORT` | `8000` | Server port |
| `LOG_LEVEL` | `DEBUG` | Loguru level |
| `PITCH_DECK_DIR` | `./generated_decks` | PPTX output directory |

---

## Testing with cURL

```bash
# 1. Submit idea
curl -X POST http://localhost:8000/api/v1/idea \
  -H "Content-Type: application/json" \
  -d '{"idea": "An AI tutor that adapts to each student learning pace using spaced repetition and real-time assessment."}'

# 2. Generate questions (use the returned idea_id)
curl -X POST http://localhost:8000/api/v1/generate-questions \
  -H "Content-Type: application/json" \
  -d '{"idea_id": "YOUR_IDEA_ID"}'

# 3. Submit answers
curl -X POST http://localhost:8000/api/v1/submit-answers \
  -H "Content-Type: application/json" \
  -d '{
    "idea_id": "YOUR_IDEA_ID",
    "answers": [
      {"question": "Q1 text here", "answer": "My answer to Q1"},
      {"question": "Q2 text here", "answer": "My answer to Q2"}
    ]
  }'

# 4. Run analysis
curl -X POST http://localhost:8000/api/v1/analyze \
  -H "Content-Type: application/json" \
  -d '{"idea_id": "YOUR_IDEA_ID"}'

# 5. Get score
curl -X POST http://localhost:8000/api/v1/score \
  -H "Content-Type: application/json" \
  -d '{"idea_id": "YOUR_IDEA_ID"}'

# 6. Generate pitch deck
curl -X POST http://localhost:8000/api/v1/generate-pitch \
  -H "Content-Type: application/json" \
  -d '{"idea_id": "YOUR_IDEA_ID"}'

# 7. Download pitch deck
curl -O http://localhost:8000/api/v1/download-pitch/YOUR_IDEA_ID
```

---

## Production Deployment Checklist

1. Set `APP_ENV=production` (hides error details in responses)
2. Use a strong `JWT_SECRET_KEY` (32+ random characters)
3. Configure `CORS_ORIGINS` to your actual frontend domain
4. Use MongoDB Atlas or a managed MongoDB instance
5. Set `LOG_LEVEL=INFO` to reduce log volume
6. Add rate limiting (e.g., `slowapi`)
7. Run behind a reverse proxy (Nginx / Caddy) with HTTPS
8. Add proper user registration and password hashing (replace demo auth)
9. Set up health check monitoring on `/health`
10. Mount `generated_decks/` on persistent storage

---

## License

MIT
