def markdown(brief):
    r = brief['recommendations']
    lines = ['# Talent market brief', '', brief['summary'], '', '## Insights', '']
    lines += [f"- **{x['confidence']}** · n={x['postings']}: {x['finding']}" for x in brief['insights']]
    lines += ['', '## Recommendations', '', f"- Title: {r['title']}", f"- Salary: {r['salary_band']}",
              f"- Skills: {', '.join(r['skills']) or 'Insufficient evidence'}", '',
              f"## Hiring outlook: {brief['hiring_outlook']}", '', brief['outlook_reason'], '', '## Run notes', '']
    lines += [f'- {n}' for n in brief['run_notes']]
    return '\n'.join(lines) + '\n'
