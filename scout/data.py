"""Bounded API access. Exceptions never include credential-bearing URLs."""
import os
import time
from datetime import datetime, timezone
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode
import httpx
from langchain_core.tools import tool
from .models import Posting
from .quota import reserve, cached, save_cache

CURRENCIES = {'gb': 'GBP', 'us': 'USD', 'in': 'INR', 'au': 'AUD', 'ca': 'CAD'}


def public_job_url(url):
    """Adzuna embeds the app ID in utm_source; remove account/credential parameters."""
    parts = urlsplit(url)
    private = {'utm_source', 'app_id', 'app_key', 'api_key', 'key'}
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if k.casefold() not in private]
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))


def fetch_adzuna(country: str, title: str, location: str, days: int, pages: int = 1):
    if country not in CURRENCIES:
        return {'postings': [], 'notes': ['Unsupported country.']}
    app_id, key = os.getenv('ADZUNA_APP_ID'), os.getenv('ADZUNA_APP_KEY')
    if not app_id or not key:
        return {'postings': [], 'notes': ['Adzuna credentials are missing.']}
    rows, notes = [], []
    with httpx.Client(timeout=20) as client:
        for page in range(1, min(pages, 3) + 1):
            query = {'country': country, 'title': title, 'location': location, 'days': days, 'page': page}
            payload = cached(query)
            response = None
            for attempt in range(3 if payload is None else 0):
                if not reserve():
                    notes.append('Adzuna request budget reached; no additional HTTP request was sent.')
                    return {'postings': rows, 'notes': notes}
                try:
                    response = client.get(
                        f'https://api.adzuna.com/v1/api/jobs/{country}/search/{page}',
                        params={'app_id': app_id, 'app_key': key, 'what': title,
                                'where': location, 'max_days_old': days,
                                'results_per_page': 50, 'sort_by': 'date'})
                    if response.status_code == 429 or response.status_code >= 500:
                        if attempt < 2:
                            time.sleep(2 ** attempt)
                            continue
                    response.raise_for_status()
                    break
                except (httpx.TimeoutException, httpx.TransportError):
                    if attempt < 2:
                        time.sleep(2 ** attempt)
                        continue
                    notes.append('Jobs API timed out or could not be reached after 3 attempts.')
                    return {'postings': rows, 'notes': notes}
                except httpx.HTTPStatusError:
                    notes.append(f'Jobs API returned HTTP {response.status_code}.')
                    return {'postings': rows, 'notes': notes}
            try:
                if payload is None:
                    payload = response.json()
                    payload['_scout_fetched_at'] = datetime.now(timezone.utc).isoformat()
                else:
                    notes.append(f"Reused cached Adzuna response fetched at {payload.get('_scout_fetched_at', 'an unrecorded earlier time')}; no new API call.")
                results = payload['results']
                if not isinstance(results, list):
                    raise ValueError('Invalid results')
                save_cache(query, payload)
            except (ValueError, KeyError, TypeError):
                notes.append('Jobs API returned an invalid payload.')
                break
            for item in results:
                try:
                    rows.append(Posting(
                        id=str(item['id']), title=item['title'],
                        employer=(item.get('company') or {}).get('display_name', 'Unknown'),
                        location=(item.get('location') or {}).get('display_name', location),
                        description=item.get('description', ''), url=public_job_url(item['redirect_url']),
                        created=item.get('created', ''), salary_min=item.get('salary_min'),
                        salary_max=item.get('salary_max'), currency=CURRENCIES[country],
                        predicted=str(item.get('salary_is_predicted', '0')) == '1'
                    ).model_dump())
                except (ValueError, KeyError, TypeError):
                    notes.append('Skipped a malformed posting.')
            if len(results) < 50:
                break
    return {'postings': rows, 'notes': notes}


@tool
def search_jobs(country: str, title: str, location: str, days: int = 30) -> dict:
    """Search real Adzuna postings. Country is gb/us/in/au/ca; days is 1..180.

    Returns up to 50 records per call, using cache and a persistent request budget.
    """
    return fetch_adzuna(country, title, location, max(1, min(days, 180)))


def demo_postings(request: dict):
    """Synthetic fixtures, never presented as live evidence."""
    return [Posting(id=f'demo-{i}', title=request['role'], employer=f'Example Employer {i + 1}',
                    location=request['location'], description='Python SQL PostgreSQL communication Excel',
                    url=f'https://example.invalid/jobs/{i}', created=datetime.now(timezone.utc).isoformat(),
                    salary_min=40000 + i * 700, salary_max=55000 + i * 700,
                    currency=CURRENCIES[request['country']]).model_dump() for i in range(24)]
