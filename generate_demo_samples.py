"""Regenerate labelled synthetic examples. Does not call external services."""
import json
from pathlib import Path
from langgraph.types import Command
from scout.graph import build_graph
from scout.render import markdown

for name, raw in [('clear', 'Data Analyst, London'), ('ambiguous', 'Engineer, Texas')]:
    graph = build_graph(demo=True)
    config = {'configurable': {'thread_id': name}}
    result = graph.invoke({'raw': raw}, config)
    if result.get('__interrupt__'):
        result = graph.invoke(Command(resume={'role': 'Software Engineer', 'location': 'Austin, Texas', 'country': 'us'}), config)
    dest = Path('samples') / ('demo-' + name)
    dest.mkdir(parents=True, exist_ok=True)
    for filename, payload in [('brief.json', result['brief']), ('questions.json', result['answers']),
                              ('evidence.json', {'synthetic': True, 'postings': result['postings'], 'metrics': result['metrics']})]:
        (dest / filename).write_text(json.dumps(payload, indent=2), encoding='utf-8')
    (dest / 'brief.md').write_text(markdown(result['brief']), encoding='utf-8')
    print(f'Wrote {dest} (synthetic demo)')
