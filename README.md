# AI Video OS

A Creator Intelligence Platform that learns creators, analyzes competitors, discovers trends, and generates video edit blueprints.

## Version

**v0.1.0** — Project Foundation (no AI features)

## Architecture

```
Channel URL → Creator Intelligence → Trend Intelligence → Idea Generator
→ Recording Director → Gameplay Intelligence → Style Matching
→ Edit Blueprint → Remotion Renderer → Human Review → Feedback Learning
```

## Project Structure

```
ai-video-os/
├── backend/       FastAPI + SQLite + async job queue
├── frontend/      Next.js dashboard (stub)
├── data/          All local data (uploads, transcripts, analysis, renders)
├── logs/          Application logs
├── docs/          Architecture and API documentation
└── scripts/       Setup and maintenance scripts
```

## Quick Start

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # Linux/macOS
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
python main.py
```

Server: http://localhost:8000
Health: http://localhost:8000/health
Docs:   http://localhost:8000/docs

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Dashboard: http://localhost:3000

## Testing

```bash
cd backend
pytest -v --cov=app --cov-report=term-missing
```

## Roadmap

| Version | Feature |
|---------|---------|
| v0.1 | Foundation — projects, assets, jobs, storage, queue |
| v0.2 | Channel Intelligence Collector (yt metadata, no AI) |
| v0.3 | Transcript Intelligence (yt-dlp + whisper.cpp) |
| v0.4 | Creator DNA Engine (first AI milestone) |

## License

Proprietary
