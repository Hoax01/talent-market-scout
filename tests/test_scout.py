from copy import deepcopy
from langgraph.types import Command
from scout.graph import build_graph
from scout.data import demo_postings, fetch_adzuna
from scout.analysis import analyse, dedupe, annual_salary
from scout.models import Brief
import pytest


@pytest.fixture(autouse=True)
def isolated_usage(monkeypatch, tmp_path):
    monkeypatch.setenv('ADZUNA_USAGE_DB', str(tmp_path / 'usage.sqlite3'))


def test_budget_and_cache(monkeypatch):
    import scout.data as module
    import httpx
    from scout.quota import request_budget, used
    monkeypatch.setenv('ADZUNA_APP_ID', 'fake-id')
    monkeypatch.setenv('ADZUNA_APP_KEY', 'fake-key')
    calls = []
    def handler(request):
        calls.append(1)
        return httpx.Response(200, json={'results': []}, request=request)
    original = httpx.Client
    monkeypatch.setattr(module.httpx, 'Client', lambda **kw: original(transport=httpx.MockTransport(handler), **kw))
    token = request_budget.set({'remaining': 1})
    try:
        fetch_adzuna('gb', 'Analyst', 'London', 30)
        fetch_adzuna('gb', 'Analyst', 'London', 30)
        denied = fetch_adzuna('gb', 'Engineer', 'London', 30)
        assert len(calls) == used() == 1
        assert 'budget' in denied['notes'][0]
    finally:
        request_budget.reset(token)


def test_persistent_cap(monkeypatch):
    from scout.quota import reserve, used
    monkeypatch.setenv('ADZUNA_REQUEST_LIMIT', '2')
    assert reserve() and reserve()
    assert not reserve()
    assert used() == 2


def fixture():
    return demo_postings({'role': 'Data Analyst', 'location': 'London', 'country': 'gb'})


def test_clear_graph_and_retry_bound():
    result = build_graph(demo=True).invoke({'raw': 'Data Analyst, London'}, {'configurable': {'thread_id': 'clear'}})
    assert result['attempts'] == 3
    assert len(result['postings']) == 24
    assert not result.get('__interrupt__')
    Brief.model_validate(result['brief'])
    assert any('synthetic' in n for n in result['brief']['run_notes'])


def test_pause_resume_same_thread_and_vague_answer():
    graph = build_graph(demo=True)
    config = {'configurable': {'thread_id': 'ambiguous'}}
    first = graph.invoke({'raw': 'Engineer, Texas'}, config)
    assert first['__interrupt__']
    again = graph.invoke(Command(resume={'role': 'not sure'}), config)
    assert again['__interrupt__']
    result = graph.invoke(Command(resume={'role': 'Software Engineer', 'location': 'Austin, Texas', 'country': 'us'}), config)
    assert result['brief']
    assert len(result['answers']) == 2
    assert result['request']['location'] == 'Austin, Texas'


def test_unresolved_clarification_stops_search():
    graph = build_graph(demo=True)
    config = {'configurable': {'thread_id': 'vague'}}
    result = graph.invoke({'raw': 'Engineer, Texas'}, config)
    for _ in range(3):
        result = graph.invoke(Command(resume={'role': 'Engineer'}), config)
    assert result['postings'] == []
    assert result['metrics']['median'] is None


def test_salary_normalization_and_missing_data():
    row = fixture()[0]
    row.update(salary_min=20, salary_max=30, period='hourly')
    assert annual_salary(row, 'GBP') == 52000
    assert annual_salary(row, 'USD') is None
    row['predicted'] = True
    assert annual_salary(row, 'GBP') is None
    row.update(predicted=False, salary_min=None)
    assert annual_salary(row, 'GBP') is None
    assert analyse([], 'GBP')['salary_coverage'] == 0


def test_large_batch_aliases_and_duplicates():
    rows = []
    for i in range(250):
        row = deepcopy(fixture()[0])
        row.update(id=str(i), employer=str(i), description='Postgres PostgreSQL postgres Python')
        rows.append(row)
    assert len(dedupe(rows + rows)) == 250
    metrics = analyse(rows, 'GBP')
    assert len(metrics['skills']['PostgreSQL']) == 250
    assert metrics['salary_n'] == 250


def test_missing_jobs_keys(monkeypatch):
    monkeypatch.delenv('ADZUNA_APP_ID', raising=False)
    monkeypatch.delenv('ADZUNA_APP_KEY', raising=False)
    assert fetch_adzuna('gb', 'Analyst', 'London', 30)['postings'] == []


def test_api_failure_redacts_keys(monkeypatch):
    import scout.data as module
    import httpx
    monkeypatch.setenv('ADZUNA_APP_ID', 'secret-id')
    monkeypatch.setenv('ADZUNA_APP_KEY', 'secret-key')
    transport = httpx.MockTransport(lambda request: httpx.Response(429, request=request))
    original = httpx.Client
    monkeypatch.setattr(module.httpx, 'Client', lambda **kwargs: original(transport=transport, **kwargs))
    monkeypatch.setattr(module.time, 'sleep', lambda _: None)
    result = fetch_adzuna('gb', 'Analyst', 'London', 30)
    assert '429' in result['notes'][0]
    assert 'secret' not in str(result)
