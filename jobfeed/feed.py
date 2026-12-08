"""Tiny job feed for freshers. Read data/jobs.json, clean it, and filter."""
import json
import re
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

CITY_ALIASES = {"bangalore": "Bengaluru", "gurgaon": "Gurugram", "delhi": "New Delhi", "navi mumbai": "Mumbai"}
_TRACKING_KEYS = {"fbclid", "gclid", "ref", "source"}
_TRACKING_PREFIXES = ("utm_",)


def load(path="data/jobs.json"):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def normalize_city(city):
    """Normalize whitespace, casing, and common city aliases."""
    if not isinstance(city, str):
        return city
    c = " ".join(city.split()).casefold()
    return CITY_ALIASES.get(c, c.title())


def min_years(experience):
    """Smallest number of years a post accepts. 'Fresher'/'Internship' = 0."""
    if not isinstance(experience, str):
        return None
    e = experience.casefold()
    if "fresher" in e or "intern" in e:
        return 0
    nums = re.findall(r"\d+", e)
    return min(map(int, nums)) if nums else None


def is_fresher(job):
    """A post is for freshers if it accepts 0 or 1 years."""
    y = min_years(job.get("experience", ""))
    return y is not None and y <= 1


def _clean_url(url):
    if not url:
        return ""
    try:
        parts = urlsplit(url.strip())
        query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
                 if k.casefold() not in _TRACKING_KEYS
                 and not any(k.casefold().startswith(prefix) for prefix in _TRACKING_PREFIXES)]
        return urlunsplit((parts.scheme.casefold(), parts.netloc.casefold(), parts.path.rstrip("/"), urlencode(sorted(query)), ""))
    except (TypeError, ValueError):
        return str(url).strip().casefold()


def dedupe(jobs):
    """Remove duplicate posts, ignoring case and URL tracking parameters."""
    seen, out = set(), []
    for job in jobs:
        key = (str(job.get("company", "")).strip().casefold(),
               str(job.get("title", "")).strip().casefold(),
               str(normalize_city(job.get("city", ""))).strip().casefold(),
               _clean_url(job.get("url", "")))
        if key not in seen:
            seen.add(key)
            out.append(job)
    return out


def _newest_first(jobs):
    return sorted(jobs, key=lambda job: str(job.get("posted_on", "")), reverse=True)


def fresher_feed(jobs):
    cleaned = [dict(j, city=normalize_city(j.get("city", ""))) for j in dedupe(jobs) if is_fresher(j)]
    return _newest_first(cleaned)


def search(jobs, city=None, role_contains=None, fresher_only=True):
    """Filter jobs by city and role text, returning newest posts first."""
    selected = dedupe(jobs)
    if fresher_only:
        selected = [job for job in selected if is_fresher(job)]
    if city:
        wanted_city = normalize_city(city).casefold()
        selected = [job for job in selected if str(normalize_city(job.get("city", ""))).casefold() == wanted_city]
    if role_contains:
        needle = str(role_contains).strip().casefold()
        selected = [job for job in selected if needle in str(job.get("title", "")).casefold()]
    return _newest_first([dict(job, city=normalize_city(job.get("city", ""))) for job in selected])
