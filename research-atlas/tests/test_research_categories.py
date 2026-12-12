"""Research-taxonomy labels reconcile with workbook dimensions and source text."""
import json
import sys
import unittest
import csv
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP/'analysis'))
from research_categories import TAXONOMY, RULES, annotate_research_categories, taxonomy_summary


class ResearchCategoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((APP/'dist/data/atlas.json').read_text())
        cls.lookup = {p['id']: p for p in cls.data['papers']}

    def test_all_workbook_values_have_explicit_mappings(self):
        self.assertEqual(TAXONOMY['source']['range'], 'D4:F48')
        self.assertEqual(TAXONOMY['source']['source_rows'], 44)
        for facet, values in TAXONOMY['source']['values'].items():
            mapped = {value for c in TAXONOMY['categories'] if c['facet'] == facet
                      for value in c['source_values']}
            self.assertEqual(mapped, set(values))
        self.assertNotIn('Both', {c['label'] for c in TAXONOMY['categories']})

    def test_evidence_is_exact_source_text_and_annotations_reproduce(self):
        for p in self.data['papers']:
            fresh = annotate_research_categories(dict(p))
            self.assertEqual(fresh['research_categories'], p['research_categories'])
            self.assertEqual(fresh['research_category_evidence'], p['research_category_evidence'])
            self.assertEqual(len(p['research_categories']), len(set(p['research_categories'])))
            if not p['agentic']:
                self.assertEqual(p['research_categories'], [])
            for label, evidence in p['research_category_evidence'].items():
                text = p[evidence['field']]
                self.assertEqual(text[evidence['start']:evidence['end']], evidence['match'])
                self.assertIn(evidence['excerpt'], text)

    def test_provenance_is_distinct_from_truth_and_behavior(self):
        self.assertIn('Provenance', self.lookup['3VimmetYBlFtyrCJWRrm9i']['research_categories'])
        self.assertIn('Governance', self.lookup['3VimmetYBlFtyrCJWRrm9i']['research_categories'])
        # CAV checks whether evidence is correct; that alone is not origin tracking.
        self.assertNotIn('Provenance', self.lookup['4QJ6CFUi340A4FzWU8BDl5']['research_categories'])
        self.assertIn('Consensus / Resilient Voting', self.lookup['4QJ6CFUi340A4FzWU8BDl5']['research_categories'])
        self.assertIn('Behavioral Profile', self.lookup['3J2Kc84zYOIZR32FBF96Ce']['research_categories'])
        # A2ABreak studies a specification; workbook labels are not copied blindly.
        self.assertNotIn('Behavioral Profile', self.lookup['3ZFVewoodcdAnhE6IbNPAM']['research_categories'])
        self.assertIn('Governance', self.lookup['3ZFVewoodcdAnhE6IbNPAM']['research_categories'])
        self.assertIn('Static Policy', self.lookup['1yE3xsIaB5Atx68jwh3moB']['research_categories'])
        self.assertIn('Attack Detection', self.lookup['01G8EJgaXgivysVWOGUoyv']['research_categories'])

    def test_counts_and_clouds_reconcile_without_forcing_unmatched_labels(self):
        summary = taxonomy_summary(self.data['papers'])
        self.assertEqual(self.data['research_taxonomy'], summary)
        self.assertEqual(summary['coverage']['agentic']['papers'], 52)
        self.assertEqual(summary['coverage']['security']['papers'], 40)
        self.assertLess(summary['coverage']['agentic']['classified'], 52)
        for name in ['agentic', 'security']:
            expected = {k: v for k, v in summary['counts'][name].items() if v}
            actual = {row['text']: row['frequency'] for row in self.data['clouds'][name+'-categories']}
            self.assertEqual(actual, expected)
            self.assertTrue((APP/f'dist/assets/wordcloud-{name}-categories.png').is_file())
        with (APP/'dist/data/topics.csv').open(newline='') as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), len(self.lookup))
        for row in rows:
            self.assertEqual(row['Research categories'],
                             '; '.join(self.lookup[row['Paper ID']]['research_categories']))


if __name__ == '__main__':
    unittest.main()
