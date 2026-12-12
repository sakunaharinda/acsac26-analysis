"""Workbook taxonomy applied as transparent title/abstract coverage annotations.

These labels indicate discussion, including surveys, comparisons and limitations.
They are not claims that a mechanism is implemented or effective.
"""
from __future__ import annotations

import json
import re
import csv
import os
import hashlib
from collections import Counter
from copy import deepcopy
from html import escape
from pathlib import Path

TAXONOMY_PATH = Path(__file__).with_name('research_taxonomy.json')
TAXONOMY = json.loads(TAXONOMY_PATH.read_text())
RULES = [(category, re.compile(category['pattern'], re.I))
         for category in TAXONOMY['categories']]


def annotate_research_categories(paper):
    paper['research_categories'] = []
    paper['research_category_evidence'] = {}
    if not paper['agentic']:
        return paper
    for category, pattern in RULES:
        for field in ['title', 'abstract']:
            text = paper[field]
            match = pattern.search(text)
            if not match:
                continue
            label = category['label']
            paper['research_categories'].append(label)
            paper['research_category_evidence'][label] = {
                'field': field, 'match': match.group(),
                'start': match.start(), 'end': match.end(),
                'excerpt': text[max(0, match.start()-80):match.end()+140],
            }
            break
    return paper


def taxonomy_summary(papers):
    summary = deepcopy(TAXONOMY)
    summary['counts'] = {}
    summary['coverage'] = {}
    for name, subset in [('agentic', [p for p in papers if p['agentic']]),
                         ('security', [p for p in papers if p['agent_security']])]:
        counts = Counter(label for p in subset for label in p['research_categories'])
        summary['counts'][name] = {c['label']: counts[c['label']] for c in TAXONOMY['categories']}
        summary['coverage'][name] = {
            'papers': len(subset),
            'classified': sum(bool(p['research_categories']) for p in subset),
        }
    return summary


def category_report(papers):
    summary = taxonomy_summary(papers)
    counts = summary['counts']['agentic']
    return ('<div id="research-categories"><h2>Workbook research categories</h2>'
            '<p>Scope, profiling basis, and output categories are adapted from the research workbook. '
            'Counts cover title/abstract discussion in the LLM-agent cohort; categories overlap and '
            'do not imply an implemented defense. Unmatched papers remain unclassified.</p><ul>'
            + ''.join(f'<li>{escape(label)}: {count} papers.</li>'
                      for label, count in sorted(counts.items(), key=lambda item: -item[1]))
            + '</ul></div>')


def category_clouds(papers, app):
    os.environ.setdefault('MPLCONFIGDIR', str(app/'cache/matplotlib'))
    from wordcloud import WordCloud
    layouts = {}
    for name, subset in [('agentic', [p for p in papers if p['agentic']]),
                         ('security', [p for p in papers if p['agent_security']])]:
        freq = Counter(label for p in subset for label in p['research_categories'])
        if not freq:
            continue
        cloud = WordCloud(width=1400, height=700, background_color=None, mode='RGBA',
                          max_words=55, random_state=42, prefer_horizontal=1,
                          collocations=False, font_path=str(app/'dist/assets/manrope.ttf'),
                          color_func=lambda *args, **kwargs: '#9f1239').generate_from_frequencies(freq)
        cloud.to_file(str(app/f'dist/assets/wordcloud-{name}-categories.png'))
        layouts[name+'-categories'] = [
            {'text': word, 'frequency': freq[word], 'font_size': int(size),
             'y': int(position[0]), 'x': int(position[1]), 'vertical': orientation is not None}
            for (word, _), size, position, orientation, _ in cloud.layout_]
    return layouts


def stamp_assets(app):
    """Keep the UI, taxonomy data, and report on the same cache version."""
    data_version = hashlib.sha256((app/'dist/data/atlas.json').read_bytes()).hexdigest()[:12]
    script_path = app/'dist/app.js'
    script = re.sub(r"fetch\('data/atlas.json(?:\?v=[^']*)?'\)",
                    f"fetch('data/atlas.json?v={data_version}')", script_path.read_text())
    script_path.write_text(script)
    for name in ['index.html', 'report.html']:
        path = app/'dist'/name
        text = path.read_text()
        for asset in ['app.js', 'style.css', 'theme.js']:
            version = hashlib.sha256((app/'dist'/asset).read_bytes()).hexdigest()[:12]
            text = re.sub(r'((?:src|href)="'+re.escape(asset)+r')(?:\?v=[^"]*)?"',
                          lambda match: match[1]+'?v='+version+'"', text)
        path.write_text(text)


def refresh_exports(app):
    """Refresh category annotations without changing embeddings or source records."""
    atlas_path = app/'dist/data/atlas.json'
    data = json.loads(atlas_path.read_text())
    for paper in data['papers']:
        annotate_research_categories(paper)
    data['research_taxonomy'] = taxonomy_summary(data['papers'])
    data['clouds'].update(category_clouds(data['papers'], app))
    atlas_path.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')))
    path = app/'dist/data/topics.csv'
    with path.open(newline='') as stream:
        reader = csv.DictReader(stream)
        fields = list(reader.fieldnames)
        rows = list(reader)
    if 'Research categories' not in fields:
        fields.append('Research categories')
    lookup = {p['id']: p for p in data['papers']}
    for row in rows:
        row['Research categories'] = '; '.join(lookup[row['Paper ID']]['research_categories'])
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    report_path = app/'dist/report.html'
    report = report_path.read_text()
    section = category_report(data['papers'])
    if 'id="research-categories"' in report:
        report = re.sub(r'<div id="research-categories">.*?</ul></div>', lambda _: section, report)
    else:
        report = report.replace('<h2>Wider agent-security literature</h2>',
                                section+'<h2>Wider agent-security literature</h2>')
    report_path.write_text(report)
    stamp_assets(app)
    print(json.dumps(data['research_taxonomy']['counts'], indent=2))


if __name__ == '__main__':
    refresh_exports(Path(__file__).resolve().parents[1])
