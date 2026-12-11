"""Exercise real graph paths with scripted model/tool boundaries; no network or keys."""
import json
from types import SimpleNamespace
import pytest
from langgraph.types import Command
from scout.models import Intake, Request, Plan, Relevance, Batch, SkillEvidence, Brief
from scout.graph import build_graph, hiring_outlook
from scout.analysis import analyse
from scout.data import demo_postings


class ScriptedModel:
    def __init__(self, ambiguous=False, malformed=False):
        self.ambiguous, self.malformed = ambiguous, malformed

    def with_structured_output(self, schema):
        self.schema = schema
        return self

    def with_retry(self, **kwargs):
        return self

    def bind_tools(self, tools, **kwargs):
        self.schema = None
        return self

    def invoke(self, messages):
        if self.schema is Intake:
            return Intake(request=Request(role='Engineer' if self.ambiguous else 'Data Analyst', location='London'),
                          questions=['Which discipline?'] if self.ambiguous else [])
        if self.schema is Plan:
            return Plan(titles=['Data Analyst'], location='London')
        if self.schema is None:
            return SimpleNamespace(tool_calls=[{'name': 'search_jobs', 'args': {'title': 'Data Analyst', 'country': 'us', 'location': 'WRONG'}, 'id': 'call-1'}])
        payload = json.loads(messages[-1][1])
        if self.schema is Relevance:
            return Relevance(relevant_ids=[p['id'] for p in payload['postings']])
        if self.schema is Batch:
            if self.malformed:
                raise ValueError('malformed output')
            return Batch(evidence=[SkillEvidence(posting_id=p['id'], skills=['Postgres', 'PostgreSQL', 'invented skill']) for p in payload])
        if self.schema is Brief:
            if self.malformed:
                raise ValueError('malformed output')
            payload['summary'] = 'There are 999999 jobs at a salary of 1234567.'
            return Brief.model_validate(payload)
        raise AssertionError('Unexpected schema')


@pytest.mark.parametrize('ambiguous', [False, True])
def test_live_graph_tool_constraints_and_evidence(monkeypatch, ambiguous):
    import scout.graph as module
    rows = demo_postings({'role': 'Data Analyst', 'location': 'London', 'country': 'gb'})
    calls = []
    def invoke(args):
        calls.append(args)
        return {'postings': rows, 'notes': []}
    monkeypatch.setattr(module, 'search_jobs', SimpleNamespace(name='search_jobs', invoke=invoke))
    graph = build_graph(model_override=ScriptedModel(ambiguous=ambiguous))
    config = {'configurable': {'thread_id': 'test'}}
    result = graph.invoke({'raw': 'Engineer, London' if ambiguous else 'Data Analyst, London'}, config)
    if ambiguous:
        assert result['__interrupt__']
        assert not calls
        result = graph.invoke(Command(resume={'role': 'Data Analyst', 'location': 'London', 'country': 'gb'}), config)
        assert result['answers'][0]['answer']['role'] == 'Data Analyst'
    assert 1 <= len(calls) <= 3
    assert all(c['country'] == 'gb' and c['location'] == 'London' for c in calls)
    assert '999999' not in result['brief']['summary']
    assert 'invented skill' not in result['metrics']['skills']
    assert len(result['metrics']['skills']['PostgreSQL']) == 24
    for insight in result['brief']['insights']:
        assert insight['postings'] == len(set(insight['evidence_ids']))
        assert set(insight['evidence_ids']) <= {p['id'] for p in rows}


def test_malformed_model_output_falls_back(monkeypatch):
    import scout.graph as module
    rows = demo_postings({'role': 'Data Analyst', 'location': 'London', 'country': 'gb'})
    monkeypatch.setattr(module, 'search_jobs', SimpleNamespace(name='search_jobs', invoke=lambda args: {'postings': rows, 'notes': []}))
    result = build_graph(model_override=ScriptedModel(malformed=True)).invoke({'raw': 'Data Analyst, London'}, {'configurable': {'thread_id': 'fallback'}})
    assert 'Python' in result['metrics']['skills']
    assert any('failed' in note for note in result['brief']['run_notes'])


def test_outlook_is_a_bounded_demand_heuristic():
    assert hiring_outlook({'count': 50, 'employer_count': 15, 'recent_ids': list(range(30))})[0] == 'Hard to fill'
    assert hiring_outlook({'count': 30, 'employer_count': 3, 'recent_ids': []})[0] == 'Favourable'
    assert hiring_outlook({'count': 0, 'employer_count': 0, 'recent_ids': []})[0] == 'Competitive'


def test_llm_batches_over_200():
    rows = []
    original = demo_postings({'role': 'Analyst', 'location': 'London', 'country': 'gb'})[0]
    for i in range(250):
        rows.append({**original, 'id': str(i)})
    metrics = analyse(rows, 'GBP', ScriptedModel())
    assert len(metrics['skills']['PostgreSQL']) == 250
    assert metrics['count'] == 250
