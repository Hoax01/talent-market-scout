import httpx
import pytest
from scout.data import fetch_adzuna
from scout.quota import request_budget, used
from scout.analysis import annual_salary, analyse


@pytest.fixture
def api(monkeypatch, tmp_path):
    import scout.data as module
    monkeypatch.setenv('ADZUNA_APP_ID', 'test-id')
    monkeypatch.setenv('ADZUNA_APP_KEY', 'test-key')
    monkeypatch.setenv('ADZUNA_USAGE_DB', str(tmp_path / 'usage.sqlite3'))
    monkeypatch.setattr(module.time, 'sleep', lambda _: None)
    original = httpx.Client
    def install(handler):
        monkeypatch.setattr(module.httpx, 'Client', lambda **kw: original(transport=httpx.MockTransport(handler), **kw))
    return install


def test_timeout_consumes_only_allowed_attempt(api):
    def handler(request):
        raise httpx.ReadTimeout('simulated', request=request)
    api(handler)
    token = request_budget.set({'remaining': 1})
    try:
        result = fetch_adzuna('gb', 'Analyst', 'London', 30)
        assert result['postings'] == [] and used() == 1
        assert 'budget' in str(result['notes'])
    finally:
        request_budget.reset(token)


def test_malformed_jobs_payload(api):
    api(lambda request: httpx.Response(200, json={'results': 'invalid'}, request=request))
    result = fetch_adzuna('gb', 'Analyst', 'London', 30)
    assert not result['postings']
    assert 'invalid payload' in result['notes'][0]


def test_no_salary_and_non_finite_values():
    row = {'currency': 'GBP', 'salary_min': float('nan'), 'salary_max': 10}
    assert annual_salary(row, 'GBP') is None
    assert analyse([], 'GBP')['median'] is None


def test_source_urls_remove_account_tracking():
    from scout.data import public_job_url
    url = public_job_url('https://www.adzuna.co.uk/jobs/land/ad/123?utm_source=private-id&app_key=secret&se=public-token')
    assert 'private-id' not in url and 'secret' not in url
    assert 'se=public-token' in url and '/123' in url
