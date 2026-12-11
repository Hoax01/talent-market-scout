import argparse
import json
from pathlib import Path
from uuid import uuid4
from dotenv import load_dotenv
from langgraph.types import Command
from .graph import build_graph
from .exports import save_run


def main():
    load_dotenv(Path(__file__).resolve().parents[1] / '.env', override=True)
    parser = argparse.ArgumentParser()
    parser.add_argument('request')
    parser.add_argument('--demo', action='store_true')
    parser.add_argument('--out', default='runs/latest')
    args = parser.parse_args()
    graph = build_graph(demo=args.demo)
    config = {'configurable': {'thread_id': str(uuid4())}}
    result = graph.invoke({'raw': args.request}, config)
    while result.get('__interrupt__'):
        print(json.dumps(result['__interrupt__'][0].value, indent=2))
        answer = {key: input(f'{key}: ') for key in ('role', 'location', 'country')}
        result = graph.invoke(Command(resume=answer), config)
    dest = Path(args.out)
    dest.mkdir(parents=True, exist_ok=True)
    save_run(result, dest, mode='demo' if args.demo else 'live')
    print(f'Saved brief, evidence and clarification history to {dest}')


if __name__ == '__main__':
    main()
