import os
import logging
import anthropic

logger = logging.getLogger(__name__)

BASE_RESUME = """
Shashidhar | Software Engineer | San Jose, CA
Email: [your-email] | LinkedIn: [your-linkedin] | GitHub: [your-github]

SUMMARY
Software Engineer with 5+ years of experience building scalable data pipelines and platforms.
MS in Computer Science from UC Riverside. Expertise in Python, Spark, Kafka, dbt, Airflow,
and cloud platforms (AWS/GCP). Proven track record of end-to-end ownership with measurable
throughput improvements at Lam Research.

EXPERIENCE
Software Engineer — Lam Research, Fremont, CA (Current)
- Designed and implemented end-to-end data pipeline architecture processing high-volume
  semiconductor manufacturing data using Python, Spark, and Kafka
- Built and maintained ETL workflows orchestrated with Apache Airflow, improving data
  throughput by [X]%
- Developed dbt models for data transformation and analytics-ready datasets
- Collaborated with cross-functional teams to define data contracts and schema standards
- Migrated legacy batch pipelines to streaming architecture using Kafka and Flume

EDUCATION
MS, Computer Science — UC Riverside
BE, Computer Science — NIT Raipur

SKILLS
Languages: Python, SQL, Scala
Big Data: Apache Spark, Kafka, Hadoop, Hive, Flume
Orchestration: Apache Airflow
Data Modeling: dbt
Cloud: AWS, GCP
Databases: PostgreSQL, MySQL, Snowflake
Tools: Git, Docker, Kubernetes
"""

def tailor_resume(job: dict) -> str:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        logger.warning("ANTHROPIC_API_KEY not set — skipping resume tailoring")
        return BASE_RESUME

    try:
        client = anthropic.Anthropic(api_key=api_key)

        prompt = f"""You are an expert resume writer. Given this job description and a base resume, 
rewrite the resume to maximize alignment with the role. 

Rules:
- Keep ALL facts true — do not invent experience or skills
- Reorder and emphasize bullet points to match what the JD prioritizes
- Mirror keywords from the JD naturally (not keyword stuffing)
- Keep the same overall structure
- Keep it to 1 page worth of content
- Output plain text, no markdown

JOB TITLE: {job.get('title')}
COMPANY: {job.get('company')}

JOB DESCRIPTION:
{job.get('description', 'No description available')[:2000]}

BASE RESUME:
{BASE_RESUME}

OUTPUT: The tailored resume only, nothing else."""

        message = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1500,
            messages=[{"role": "user", "content": prompt}]
        )
        return message.content[0].text

    except Exception as e:
        logger.error(f"Resume tailoring failed: {e}")
        return BASE_RESUME


def get_base_resume() -> str:
    return BASE_RESUME
