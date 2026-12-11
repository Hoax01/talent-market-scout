"""Portable sample exports; credentials, checkpoint objects and cached API payloads stay private."""
import json
from datetime import datetime, timezone
from pathlib import Path
from .models import Brief
from .render import markdown
from .data import public_job_url


def save_run(state, directory, mode):
    brief = Brief.model_validate(state['brief']).model_dump()
    destination = Path(directory)
    destination.mkdir(parents=True, exist_ok=True)
    payloads = {
        'brief.json': brief,
        'questions.json': state.get('answers', []),
        'evidence.json': {'postings': [{**p, 'url': public_job_url(p['url'])} for p in state['postings']], 'metrics': state['metrics']},
        'run.json': {'mode': mode, 'exported_at': datetime.now(timezone.utc).isoformat(),
                     'request': state.get('request'), 'original_request': state.get('raw'),
                     'plan': state.get('plan'), 'fetch_rounds': state.get('attempts'),
                     'notes': state.get('notes', [])},
    }
    for name, payload in payloads.items():
        (destination / name).write_text(json.dumps(payload, indent=2, allow_nan=False), encoding='utf-8')
    (destination / 'brief.md').write_text(markdown(brief), encoding='utf-8')
