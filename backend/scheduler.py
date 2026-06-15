import json
import logging
from datetime import datetime
from backend.database import get_conn, get_config
from backend.scrapers.job_scraper import scrape_jobs
from backend.services.scorer import score_jobs
from backend.services.resume_tailor import tailor_resume

logger = logging.getLogger(__name__)

def run_job_search():
    logger.info(f"[{datetime.utcnow().isoformat()}] Running scheduled job search...")

    try:
        search_mode = get_config("search_mode", "cap_exempt")
        titles_raw = get_config("job_titles", '["Data Engineer", "Senior Data Engineer"]')
        locations_raw = get_config("locations", '["Remote", "San Jose CA"]')
        skills_raw = get_config("skills", '["Python", "Spark", "Kafka"]')
        min_score = int(get_config("min_match_score", "60"))

        titles = json.loads(titles_raw)
        locations = json.loads(locations_raw)
        skills = json.loads(skills_raw)

        # 1. Scrape
        raw_jobs = scrape_jobs(titles, locations, search_mode)
        logger.info(f"Scraped {len(raw_jobs)} raw jobs")

        # 2. Score
        scored_jobs = score_jobs(raw_jobs, skills)
        qualified = [j for j in scored_jobs if j["match_score"] >= min_score]
        logger.info(f"Qualified jobs (score >= {min_score}): {len(qualified)}")

        # 3. Save new jobs + tailor resumes
        conn = get_conn()
        saved = 0
        for job in qualified:
            try:
                existing = conn.execute(
                    "SELECT id FROM jobs WHERE external_id = ?", (job["external_id"],)
                ).fetchone()
                if existing:
                    continue

                # Tailor resume for top matches
                tailored = ""
                if job["match_score"] >= 70:
                    logger.info(f"Tailoring resume for: {job['title']} @ {job['company']}")
                    tailored = tailor_resume(job)

                conn.execute("""
                    INSERT INTO jobs (
                        external_id, title, company, location, description,
                        apply_url, source, search_mode, match_score, match_reasons,
                        is_cap_exempt, tailored_resume, posted_at, found_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))
                """, (
                    job["external_id"],
                    job["title"],
                    job["company"],
                    job.get("location", ""),
                    job.get("description", ""),
                    job.get("apply_url", ""),
                    job.get("source", ""),
                    search_mode,
                    job["match_score"],
                    job.get("match_reasons", "[]"),
                    job.get("is_cap_exempt", 0),
                    tailored,
                    job.get("posted_at", ""),
                ))
                saved += 1
            except Exception as e:
                logger.error(f"Error saving job {job.get('title')}: {e}")

        conn.commit()
        conn.close()
        logger.info(f"Search complete: {saved} new jobs saved")

    except Exception as e:
        logger.error(f"Job search pipeline failed: {e}", exc_info=True)
