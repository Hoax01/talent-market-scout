import json
from uuid import uuid4
from pathlib import Path
from dotenv import load_dotenv
import streamlit as st
from langgraph.types import Command
from scout.graph import build_graph
from scout.render import markdown

load_dotenv(override=True)
st.set_page_config(page_title='Talent Market Scout', page_icon='🔎', layout='wide')
st.title('Talent Market Scout')
st.caption('Evidence-backed hiring briefs · clarify → search → analyse → brief')
sample_root = Path(__file__).parent / 'samples'
available = [name for name in ('clear', 'ambiguous') if (sample_root / name / 'brief.json').exists()]
choice = st.sidebar.selectbox('Saved sample', available) if available else None
saved = sample_root / choice if choice else sample_root
if choice and st.sidebar.button('Open saved brief (no API calls)'):
    evidence = json.loads((saved / 'evidence.json').read_text(encoding='utf-8'))
    st.session_state.result = {'brief': json.loads((saved / 'brief.json').read_text(encoding='utf-8')), **evidence}
    st.session_state.result_mode = 'saved real-data snapshot'
    st.session_state.demo_mode = False
st.session_state.setdefault('demo_mode', True)
demo = st.sidebar.toggle('Offline demo', key='demo_mode')
if not demo:
    from scout.quota import used
    import os
    st.sidebar.caption(f"Adzuna requests tracked locally: {used()} / {os.getenv('ADZUNA_REQUEST_LIMIT', '25')}")
    st.sidebar.caption('Default: at most 1 new Adzuna request per run. Cached results may be reused.')
if demo:
    st.warning('Demo mode uses synthetic postings. These results are not real market evidence.')
raw = st.text_input('Hiring request', 'Data Analyst, London')
if st.button('Start new brief', type='primary'):
    try:
        graph = build_graph(demo=demo)
        config = {'configurable': {'thread_id': str(uuid4())}}
        st.session_state.update(graph=graph, config=config, result=None, result_mode='offline synthetic demo' if demo else 'live API run')
        with st.spinner('Building your brief…'):
            st.session_state.result = graph.invoke({'raw': raw}, config)
    except Exception as error:
        st.error(str(error) if isinstance(error, ValueError) else 'Run failed. Check credentials, model access and network, then start a new run.')

result = st.session_state.get('result')
if result and result.get('__interrupt__'):
    payload = result['__interrupt__'][0].value
    st.subheader('A little more detail')
    for question in payload['questions']:
        st.write(question)
    req = payload['request']
    with st.form('clarification'):
        role = st.text_input('Specific role', req['role'])
        location = st.text_input('City / search area', req['location'])
        countries = ['gb', 'us', 'in', 'au', 'ca']
        country = st.selectbox('Country', countries, index=countries.index(req['country']))
        details = st.text_input('Other details', req.get('details', ''))
        if st.form_submit_button('Resume brief'):
            try:
                with st.spinner('Resuming…'):
                    st.session_state.result = st.session_state.graph.invoke(Command(resume={
                        'role': role, 'location': location, 'country': country, 'details': details}), st.session_state.config)
                st.rerun()
            except Exception:
                st.error('Could not resume. Check network/model access and retry.')
elif result and result.get('brief'):
    brief = result['brief']
    st.info(f"Displayed result: {st.session_state.get('result_mode', 'previous run')}. Starting a new brief uses the mode selected in the sidebar.")
    st.markdown(markdown(brief))
    if not any('synthetic' in note.lower() for note in brief['run_notes']):
        st.caption('Data source: The Adzuna API — https://www.adzuna.co.uk/')
    left, right = st.columns(2)
    left.download_button('Download JSON', json.dumps(brief, indent=2), 'brief.json', 'application/json')
    right.download_button('Download Markdown', markdown(brief), 'brief.md', 'text/markdown')
    st.download_button('Download evidence', json.dumps({'postings': result['postings'], 'metrics': result['metrics']}, indent=2), 'evidence.json', 'application/json')
    with st.expander('Evidence and computed metrics'):
        st.json(result['metrics'])
        st.dataframe(result['postings'])
