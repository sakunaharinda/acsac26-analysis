"""Render two readable social charts from the saved, source-checked analysis.

Run: .venv/bin/python research-atlas/analysis/create_linkedin_figures.py
The reference supplies the chart style; all values come from atlas.json.
"""
from __future__ import annotations

import hashlib
import json
import os
import textwrap
import zipfile
from collections import Counter
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
os.environ.setdefault('MPLCONFIGDIR', str(APP/'cache/matplotlib'))
os.environ.setdefault('XDG_CACHE_HOME', str(APP/'cache'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch
from matplotlib.ticker import MultipleLocator

OUT = APP/'social/linkedin'
SIZE = (1800, 1200)
BG = '#faf9f6'
ACCENT = '#9f1239'
INK = '#292524'
BODY = '#62574e'
GRID = '#e7dfdb'


def configure_font():
    from fontTools.ttLib import TTFont
    from fontTools.varLib.instancer import instantiateVariableFont
    cache = APP/'cache/social-fonts'
    cache.mkdir(parents=True, exist_ok=True)
    for weight in [400, 600]:
        face = cache/f'Manrope-{weight}.ttf'
        if not face.exists():
            font = instantiateVariableFont(TTFont(APP/'dist/assets/manrope.ttf'),
                                           {'wght': weight}, inplace=False, updateFontNames=True)
            font.save(face)
        font_manager.fontManager.addfont(str(face))
    name = font_manager.FontProperties(fname=str(cache/'Manrope-400.ttf')).get_name()
    plt.rcParams.update({'font.family': name, 'svg.fonttype': 'path',
                         'axes.unicode_minus': False})
    return name


def bar_chart(title, subtitle, rows, denominator, step, notes, stem):
    """One unit per chart; percentage labels use its stated paper cohort."""
    fig = plt.figure(figsize=(12, 8), dpi=150, facecolor=BG)
    fig.text(.035, .950, title, fontsize=23, fontweight=600, color=INK, va='top')
    fig.text(.035, .897, subtitle, fontsize=12, color=BODY, va='top')
    ax = fig.add_axes([.342, .186, .608, .645])
    ax.set_facecolor(BG)
    maximum = max(count for _, count in rows)
    ax.set_xlim(0, maximum*1.25)
    ax.set_ylim(-.55, len(rows)-.45)
    ax.invert_yaxis()
    ax.set_yticks(range(len(rows)), ['\n'.join(textwrap.wrap(label, 34, break_long_words=False))
                                    for label, _ in rows])
    ax.tick_params(axis='y', length=0, pad=13, labelsize=12.2, labelcolor=BODY)
    ax.tick_params(axis='x', length=0, pad=10, labelsize=11, labelcolor=BODY)
    ax.xaxis.set_major_locator(MultipleLocator(step))
    ax.set_axisbelow(True)
    ax.grid(axis='x', color=GRID, linestyle=(0, (4, 4)), linewidth=.8)
    for spine in ax.spines.values():
        spine.set_visible(False)
    for i, (_, count) in enumerate(rows):
        ax.add_patch(FancyBboxPatch((0, i-.33), count, .66,
                                   boxstyle='round,pad=0,rounding_size=0.10',
                                   facecolor=ACCENT, edgecolor='none', zorder=3))
        ax.text(count+maximum*.022, i, f'{count}  ({100*count/denominator:.1f}%)',
                fontsize=10.4, color=INK, va='center')
    ax.set_xlabel('Number of papers', fontsize=11, color=BODY, labelpad=13)
    fig.text(.035, .089, notes[0], fontsize=9.3, color=BODY, va='top')
    fig.text(.035, .065, notes[1], fontsize=9.3, color=BODY, va='top')
    fig.text(.035, .026, 'sakunah.com/acsac26', fontsize=9.5, color=INK, va='bottom')
    fig.text(.965, .026, 'ACSAC 2026 · Independent proceedings analysis',
             fontsize=9.3, color=BODY, va='bottom', ha='right')
    # Inspect actual text extents to catch clipped long labels before saving.
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    bounds = fig.bbox
    for artist in [*fig.texts, *ax.get_yticklabels(), *ax.texts]:
        box = artist.get_window_extent(renderer)
        if box.x0 < bounds.x0 or box.x1 > bounds.x1 or box.y0 < bounds.y0 or box.y1 > bounds.y1:
            raise ValueError(f'Clipped chart text: {artist.get_text()}')
    fig.savefig(OUT/f'{stem}.png', dpi=150, facecolor=BG)
    fig.savefig(OUT/f'{stem}.svg', facecolor=BG,
                metadata={'Creator': 'ACSAC Research Atlas / Matplotlib'})
    plt.close(fig)


def overall(data):
    counts = Counter(p['theme'] for p in data['papers'])
    rows = sorted([(theme['label'], counts[theme['id']]) for theme in data['themes']],
                  key=lambda row: -row[1])
    assert sum(count for _, count in rows) == len(data['papers']) == 213
    bar_chart('Research topic distribution',
              '213 ACSAC 2026 papers · 98 main-conference + 115 workshop papers',
              rows, 213, 10,
              ['One exploratory semantic theme per paper; the ten groups sum to 213. Labels are analyst interpretations.',
               'This is a thematic distribution, not a measure of research impact or change over time.'],
              '01-overall-topic-distribution')
    return {'denominator': 213, 'unit': 'Papers assigned to each exclusive semantic theme',
            'exclusive': True, 'values': dict(rows)}


def agentic(data):
    cohort = [p for p in data['papers'] if p['agentic']]
    security = sum(p['agent_security'] for p in cohort)
    # Roll the three nested provenance labels into one distinct-paper count.
    groups = [
        ('Governance', {'Governance'}),
        ('Provenance / lineage', {'Provenance', 'Provenance Lineage', 'Provenance Graph'}),
        ('Static policy', {'Static Policy'}),
        ('Access-control policies', {'Access Control Policies'}),
        ('Attack detection', {'Attack Detection'}),
        ('Observability / auditing', {'Observability / Auditing'}),
        ('Behavioral profiling', {'Behavioral Profile'}),
        ('Execution isolation', {'Execution Isolation'}),
        ('Consensus / resilient voting', {'Consensus / Resilient Voting'}),
        ('Anomaly detection', {'Anomaly Detection'}),
    ]
    rows = sorted([(label, sum(bool(set(p['research_categories']) & labels) for p in cohort))
                   for label, labels in groups], key=lambda row: -row[1])
    assert len(cohort) == 52 and security == 40
    bar_chart('Agentic AI research topics',
              '52 LLM-agent papers · 40 address agent security',
              rows, len(cohort), 5,
              ['Categories overlap and count title/abstract discussion, including comparisons; they do not imply implemented defenses.',
               'Provenance, lineage, and provenance-graph labels are combined; each paper counts once per displayed topic.'],
              '02-agentic-ai-topics')
    return {'denominator': len(cohort), 'security_of_agents': security,
            'unit': 'Distinct papers per overlapping workbook-derived category',
            'exclusive': False, 'values': dict(rows),
            'mappings': {label: sorted(labels) for label, labels in groups}}


def post(data, values):
    n = len(data['papers'])
    ai = values['02-agentic-ai-topics']
    overall_counts = list(values['01-overall-topic-distribution']['values'].values())
    topics = ai['values']
    return f'''I analysed {n} papers from ACSAC 2026’s main conference and workshops to map the research landscape and take a closer look at agentic AI security.

The largest exploratory theme was agentic AI security and governance ({overall_counts[0]} papers), followed by detection, defence and threat intelligence ({overall_counts[1]}), and hardware trust, cryptography and secure execution ({overall_counts[2]}).

Using a separate scope review, I identified {ai['denominator']} papers addressing LLM-agent systems. {ai['security_of_agents']} of those addressed the security of agents themselves.

Within that {ai['denominator']}-paper cohort, overlapping topic labels highlighted governance ({topics['Governance']} papers), provenance or lineage ({topics['Provenance / lineage']}), access-control policies ({topics['Access-control policies']}), and attack detection ({topics['Attack detection']}).

The first figure assigns each paper to one broad semantic theme. The second uses overlapping topic labels from titles and abstracts. These counts describe research coverage, not deployed capabilities or effectiveness.

Explore the analysis: https://sakunah.com/acsac26/

The findings sharpen the future research questions I want to test:

• How can we verify evidence across agent boundaries while distinguishing its origin from its factual correctness?
• How can approved intent remain bound to the side effect actually executed, including across delegation and changing tool state?
• How can policies adapt without learning poisoned behaviour or expanding an agent’s authority unsafely?
• How can we recover trustworthy persistent state and evaluate security with independent evidence while preserving useful work?

For cybersecurity, AI and governance professionals across Aotearoa New Zealand: which of these areas deserves more attention in practice? I’d welcome connections with researchers, engineers and practitioners working on these problems. Let’s connect, compare experiences and discuss your thoughts on the most useful next steps.

#ACSAC2026 #AgenticAI #AISecurity #AIGovernance #Cybersecurity #NewZealand
'''


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    font = configure_font()
    data_path = APP/'dist/data/atlas.json'
    data = json.loads(data_path.read_text())
    # Delete only the superseded assets produced by the previous social builder.
    for stem in ['01-overall-research-keywords', '02-agentic-ai-and-security',
                 '03-agent-security-evaluation-gap']:
        for suffix in ['.png', '.svg']:
            (OUT/(stem+suffix)).unlink(missing_ok=True)
    (OUT/'review-contact-sheet.jpg').unlink(missing_ok=True)
    (OUT/'linkedin-post-kit.zip').unlink(missing_ok=True)
    figures = {'01-overall-topic-distribution': overall(data),
               '02-agentic-ai-topics': agentic(data)}
    draft = post(data, figures)
    (OUT/'linkedin-post.txt').write_text(draft)
    alt = []
    for i, (stem, figure) in enumerate(figures.items(), 1):
        counts = '; '.join(f'{label}: {count}' for label, count in figure['values'].items())
        rule = ('Each paper appears in one exploratory semantic theme.' if figure['exclusive']
                else 'Labels overlap and reflect title/abstract coverage; provenance labels are merged without double-counting.')
        alt.append(f'Figure {i}. {figure["unit"]}. Denominator: {figure["denominator"]} papers. {counts}. {rule}')
    (OUT/'alt-text.txt').write_text('\n\n'.join(alt)+'\n')
    manifest = {'source': 'research-atlas/dist/data/atlas.json',
                'source_sha256': hashlib.sha256(data_path.read_bytes()).hexdigest(),
                'created_for': 'LinkedIn draft; not posted', 'size_pixels': list(SIZE),
                'renderer': 'Matplotlib', 'font': font,
                'palette': {'source': 'Portfolio palette retained in dist/style.css',
                            'background': BG, 'accent': ACCENT, 'ink': INK, 'body': BODY, 'grid': GRID},
                'figures': figures,
                'post_characters': len(draft)}
    (OUT/'figure-data.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n')
    from PIL import Image
    for stem in figures:
        with Image.open(OUT/f'{stem}.png') as image:
            assert image.size == SIZE
    with zipfile.ZipFile(OUT/'linkedin-post-kit.zip', 'w', zipfile.ZIP_DEFLATED) as archive:
        for stem in figures:
            for suffix in ['.png', '.svg']:
                archive.write(OUT/(stem+suffix), stem+suffix)
        for name in ['linkedin-post.txt', 'alt-text.txt', 'figure-data.json']:
            archive.write(OUT/name, name)
    print(json.dumps({'figures': list(figures), 'output': str(OUT),
                      'post_characters': len(draft)}, indent=2))


if __name__ == '__main__':
    main()
