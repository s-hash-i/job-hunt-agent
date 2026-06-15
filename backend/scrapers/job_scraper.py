import requests
from bs4 import BeautifulSoup
import hashlib
import logging
import time
import random
from datetime import datetime
from typing import Optional
from urllib.parse import urlencode, quote_plus

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}

CAP_EXEMPT_KEYWORDS = [
    "university", "college", "institute", "research", "nonprofit",
    "foundation", "hospital", "medical center", "health system",
    "national lab", "government", "public health", "education"
]

def make_job_id(source: str, url: str, title: str, company: str) -> str:
    raw = f"{source}:{url}:{title}:{company}"
    return hashlib.md5(raw.encode()).hexdigest()

def is_cap_exempt_employer(company: str, description: str = "") -> bool:
    text = f"{company} {description}".lower()
    return any(kw in text for kw in CAP_EXEMPT_KEYWORDS)

def scrape_indeed(titles: list, locations: list, search_mode: str) -> list:
    jobs = []
    for title in titles[:3]:  # limit to avoid rate limiting
        for location in locations[:2]:
            try:
                params = {
                    "q": title,
                    "l": location,
                    "sort": "date",
                    "fromage": "1",  # last 24 hours
                }
                if search_mode == "cap_exempt":
                    params["q"] += " university OR nonprofit OR research institute"

                url = f"https://www.indeed.com/jobs?{urlencode(params)}"
                resp = requests.get(url, headers=HEADERS, timeout=10)
                soup = BeautifulSoup(resp.text, "html.parser")

                cards = soup.select("div.job_seen_beacon") or soup.select("[data-jk]")
                for card in cards[:10]:
                    try:
                        title_el = card.select_one("h2.jobTitle span, [data-testid='jobTitle']")
                        company_el = card.select_one("[data-testid='company-name'], .companyName")
                        loc_el = card.select_one("[data-testid='text-location'], .companyLocation")
                        link_el = card.select_one("a[data-jk], a[href*='/rc/clk']")

                        if not title_el or not company_el:
                            continue

                        job_title = title_el.get_text(strip=True)
                        company = company_el.get_text(strip=True)
                        job_location = loc_el.get_text(strip=True) if loc_el else location
                        jk = card.get("data-jk") or (link_el.get("data-jk") if link_el else None)
                        apply_url = f"https://www.indeed.com/viewjob?jk={jk}" if jk else url

                        jobs.append({
                            "external_id": make_job_id("indeed", apply_url, job_title, company),
                            "title": job_title,
                            "company": company,
                            "location": job_location,
                            "apply_url": apply_url,
                            "source": "Indeed",
                            "description": "",
                            "is_cap_exempt": 1 if is_cap_exempt_employer(company) else 0,
                            "posted_at": datetime.utcnow().isoformat(),
                        })
                    except Exception as e:
                        logger.debug(f"Error parsing Indeed card: {e}")
                        continue

                time.sleep(random.uniform(2, 4))
            except Exception as e:
                logger.warning(f"Indeed scrape failed for '{title}' in '{location}': {e}")
    return jobs


def scrape_linkedin(titles: list, locations: list, search_mode: str) -> list:
    jobs = []
    for title in titles[:3]:
        try:
            keywords = title
            if search_mode == "cap_exempt":
                keywords += " university research nonprofit"

            params = {
                "keywords": keywords,
                "location": "United States",
                "f_TPR": "r86400",  # last 24 hours
                "sortBy": "DD",
            }
            url = f"https://www.linkedin.com/jobs/search/?{urlencode(params)}"
            resp = requests.get(url, headers=HEADERS, timeout=10)
            soup = BeautifulSoup(resp.text, "html.parser")

            cards = soup.select("div.base-card, li.jobs-search__results-list > div")
            for card in cards[:10]:
                try:
                    title_el = card.select_one("h3.base-search-card__title, h3")
                    company_el = card.select_one("h4.base-search-card__subtitle, a.hidden-nested-link")
                    loc_el = card.select_one("span.job-search-card__location")
                    link_el = card.select_one("a.base-card__full-link, a[href*='linkedin.com/jobs']")

                    if not title_el or not company_el:
                        continue

                    job_title = title_el.get_text(strip=True)
                    company = company_el.get_text(strip=True)
                    job_location = loc_el.get_text(strip=True) if loc_el else "Unknown"
                    apply_url = link_el.get("href", "").split("?")[0] if link_el else url

                    jobs.append({
                        "external_id": make_job_id("linkedin", apply_url, job_title, company),
                        "title": job_title,
                        "company": company,
                        "location": job_location,
                        "apply_url": apply_url,
                        "source": "LinkedIn",
                        "description": "",
                        "is_cap_exempt": 1 if is_cap_exempt_employer(company) else 0,
                        "posted_at": datetime.utcnow().isoformat(),
                    })
                except Exception as e:
                    logger.debug(f"Error parsing LinkedIn card: {e}")
                    continue

            time.sleep(random.uniform(3, 5))
        except Exception as e:
            logger.warning(f"LinkedIn scrape failed for '{title}': {e}")
    return jobs


def scrape_jobs(titles: list, locations: list, search_mode: str = "cap_exempt") -> list:
    logger.info(f"Starting scrape: mode={search_mode}, titles={titles[:3]}")
    all_jobs = []
    all_jobs.extend(scrape_linkedin(titles, locations, search_mode))
    all_jobs.extend(scrape_indeed(titles, locations, search_mode))

    # Filter cap_exempt mode
    if search_mode == "cap_exempt":
        all_jobs = [j for j in all_jobs if j.get("is_cap_exempt") == 1]

    # Deduplicate by external_id
    seen = set()
    unique = []
    for job in all_jobs:
        if job["external_id"] not in seen:
            seen.add(job["external_id"])
            unique.append(job)

    logger.info(f"Scrape complete: {len(unique)} unique jobs found")
    return unique
