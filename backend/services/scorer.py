import json
import re
import logging

logger = logging.getLogger(__name__)

SKILL_WEIGHTS = {
    # Core skills - high weight
    "python": 15,
    "sql": 12,
    "spark": 12,
    "kafka": 12,
    "airflow": 10,
    "dbt": 10,
    # Cloud
    "aws": 8,
    "gcp": 8,
    "azure": 6,
    # Supporting
    "hadoop": 6,
    "scala": 6,
    "hive": 5,
    "databricks": 8,
    "snowflake": 8,
    "pipeline": 5,
    "etl": 5,
    "elt": 5,
    "data engineering": 10,
    "data platform": 8,
}

TITLE_MATCH_SCORES = {
    "senior data engineer": 30,
    "data engineer": 25,
    "data platform engineer": 25,
    "pipeline engineer": 20,
    "analytics engineer": 20,
    "data infrastructure": 18,
    "staff data engineer": 28,
    "lead data engineer": 28,
}

NEGATIVE_SIGNALS = [
    "machine learning engineer",
    "ml engineer",
    "data scientist",
    "front end",
    "frontend",
    "ios developer",
    "android developer",
    "java developer",
    "net developer",
    "ruby",
    "php developer",
    "entry level",
    "intern",
]

def score_job(job: dict, user_skills: list = None) -> tuple[int, list]:
    score = 0
    reasons = []

    title = (job.get("title") or "").lower()
    description = (job.get("description") or "").lower()
    company = (job.get("company") or "").lower()
    text = f"{title} {description}"

    # Negative signals — bail early
    for neg in NEGATIVE_SIGNALS:
        if neg in text:
            return 0, [f"Filtered: contains '{neg}'"]

    # Title match
    for title_kw, pts in TITLE_MATCH_SCORES.items():
        if title_kw in title:
            score += pts
            reasons.append(f"Title match: '{title_kw}' (+{pts})")
            break

    # Skill matches
    skills_to_check = user_skills or list(SKILL_WEIGHTS.keys())
    matched_skills = []
    for skill in skills_to_check:
        skill_lower = skill.lower()
        weight = SKILL_WEIGHTS.get(skill_lower, 4)
        if skill_lower in text:
            score += weight
            matched_skills.append(skill)

    if matched_skills:
        reasons.append(f"Skills matched: {', '.join(matched_skills[:6])}")

    # Cap-exempt bonus
    if job.get("is_cap_exempt"):
        score += 10
        reasons.append("Cap-exempt employer (+10)")

    # Remote bonus
    location = (job.get("location") or "").lower()
    if "remote" in location:
        score += 5
        reasons.append("Remote role (+5)")
    elif any(loc in location for loc in ["san jose", "bay area", "san francisco", "fremont", "santa clara"]):
        score += 5
        reasons.append("Bay Area location (+5)")

    # Cap score at 100
    score = min(score, 100)
    return score, reasons


def score_jobs(jobs: list, user_skills: list = None) -> list:
    scored = []
    for job in jobs:
        score, reasons = score_job(job, user_skills)
        if score > 0:
            job["match_score"] = score
            job["match_reasons"] = json.dumps(reasons)
            scored.append(job)

    scored.sort(key=lambda x: x["match_score"], reverse=True)
    return scored
