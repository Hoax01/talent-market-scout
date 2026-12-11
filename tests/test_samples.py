import json
from pathlib import Path
from scout.models import Brief, Posting
from scout.analysis import annual_salary
from statistics import median


def test_real_submission_samples_are_traceable():
    root = Path(__file__).resolve().parents[1] / 'samples'
    for name in ('clear', 'ambiguous'):
        folder = root / name
        metadata = json.loads((folder / 'run.json').read_text(encoding='utf-8'))
        assert metadata['mode'] in ('real-data-snapshot', 'live-scripted-clarification')
        brief = Brief.model_validate_json((folder / 'brief.json').read_text(encoding='utf-8'))
        evidence = json.loads((folder / 'evidence.json').read_text(encoding='utf-8'))
        rows = [Posting.model_validate(p).model_dump() for p in evidence['postings']]
        ids = {p['id'] for p in rows}
        assert rows and all(not i.startswith('demo-') for i in ids)
        assert evidence['metrics']['count'] == len(ids)
        for insight in brief.insights:
            assert set(insight.evidence_ids) <= ids
            assert insight.postings == len(set(insight.evidence_ids))
        values = [annual_salary(p, evidence['metrics']['currency']) for p in rows]
        values = [v for v in values if v is not None]
        assert evidence['metrics']['salary_n'] == len(values)
        assert evidence['metrics']['median'] == (median(values) if values else None)
        answers = json.loads((folder / 'questions.json').read_text(encoding='utf-8'))
        assert bool(answers) == (name == 'ambiguous')
