# Job Hunt Agent 🎯

Automated job search agent for Data Engineering roles with a daily digest dashboard.
Searches LinkedIn & Indeed every 30 minutes, scores jobs by skill match, and generates
tailored resumes using Claude AI — so you review only the best matches when you get home.

## Features

- **Automated search** every 30 minutes (LinkedIn + Indeed)
- **Smart scoring** based on your skills (Python, Spark, Kafka, dbt, Airflow, SQL...)
- **Cap-Exempt H-1B mode** — filters for universities, nonprofits, research labs (default)
- **Resume tailoring** via Claude API for jobs with match score ≥ 70
- **Dashboard** — review, save, skip, and mark jobs as applied
- **Cloud-hosted** on Railway — check from phone, laptop, anywhere

## Local Development

```bash
# 1. Clone the repo
git clone https://github.com/YOUR_USERNAME/job-hunt-agent
cd job-hunt-agent

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set up environment
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY

# 5. Run
uvicorn backend.main:app --reload --port 8000

# Open http://localhost:8000
```

## Deploy to Railway

1. Push this repo to GitHub
2. Go to [railway.app](https://railway.app) → New Project → Deploy from GitHub
3. Select this repo
4. Add environment variable: `ANTHROPIC_API_KEY` = your key
5. Deploy — Railway auto-detects Python and runs it

## Configuration

Edit your search criteria in the dashboard Settings (coming soon) or directly in `backend/database.py`:

- **Job titles** to search
- **Skills** to match against
- **Locations** (Remote, Bay Area, etc.)
- **Minimum match score** threshold (default: 60)
- **Search mode** (cap_exempt / all_jobs)

## Update Your Resume

Edit `backend/services/resume_tailor.py` → update the `BASE_RESUME` variable with your actual details.

## Architecture

```
backend/
  main.py           — FastAPI app + scheduler startup
  database.py       — SQLite setup + config helpers
  scheduler.py      — Orchestrates the search pipeline
  scrapers/
    job_scraper.py  — LinkedIn + Indeed scraping
  services/
    scorer.py       — Skill-based job scoring
    resume_tailor.py — Claude API resume tailoring
  routers/
    jobs.py         — Job CRUD API
    settings.py     — Config API
frontend/
  index.html        — Dashboard UI
```
