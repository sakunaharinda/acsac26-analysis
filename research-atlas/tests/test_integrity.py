"""Independent checks of source fidelity, analysis reconciliation, and evidence links."""
import csv
import hashlib
import json
import sys
import unittest
from collections import Counter
from pathlib import Path

APP=Path(__file__).resolve().parents[1]
ROOT=APP.parent
sys.path.insert(0,str(APP/'analysis'))
from audit import normalize
from sources import load_proceedings


class IntegrityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=json.loads((APP/'dist/data/atlas.json').read_text())
        cls.papers=cls.data['papers'];cls.lookup={p['id']:p for p in cls.papers}

    def test_complete_reconciled_collection(self):
        source=load_proceedings(ROOT)
        expected={e['eid'] for e in source['entries']['entities'].values() if e['type']=='AP'}
        self.assertEqual(set(self.lookup),expected)
        self.assertEqual(len(self.papers),213)
        self.assertEqual(sum(p['venue']=='Main conference' for p in self.papers),98)

    def test_every_abstract_and_corrected_title_match_pdf(self):
        for p in self.papers:
            cache=json.loads((APP/'cache/papers'/f"{p['id']}.json").read_text())
            first=normalize('\n'.join(cache['pages'][:2]))
            self.assertIn(normalize(p['abstract']),first,p['title'])
            self.assertIn(normalize(p['title']),first,p['title'])

    def test_pdf_values_survive_conflicting_metadata(self):
        p=self.lookup['4860LFq3zNTwY9Qk8Kh3GG']
        self.assertIn('83%',p['abstract'])
        self.assertIn('30',p['abstract'])
        self.assertNotIn('80%',p['abstract'])
        self.assertEqual(self.lookup['dyTV5vWMvdUvZvazXxAbx']['title'],'TRACE: Topology-Aware Graph Contrastive Learning for Resilient Intrusion Detection')
        self.assertEqual(self.lookup['5OSanY1I3QN10KB6qcrVVR']['authors'][0],'Mar Llambí-Morillas')

    def test_export_fingerprints_and_preserved_original(self):
        audit=json.loads((APP/'dist/data/audit.json').read_text())
        self.assertEqual(hashlib.sha256((ROOT/'ACSAC_2026_Papers.original.csv').read_bytes()).hexdigest(),audit['input_sha256'])
        self.assertEqual(hashlib.sha256((ROOT/'ACSAC_2026_Papers.csv').read_bytes()).hexdigest(),audit['corrected_sha256'])
        self.assertEqual((ROOT/'ACSAC_2026_Papers.csv').read_bytes(),(APP/'dist/data/papers-verified.csv').read_bytes())
        with (ROOT/'ACSAC_2026_Papers.csv').open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),213)
        self.assertIn('Legacy Topic Labels',rows[0])

    def test_source_keywords_not_legacy_annotations(self):
        self.assertEqual(sum(p['keyword_source']=='Not supplied' for p in self.papers),17)
        for p in self.papers:
            if p['keyword_source']=='Not supplied':self.assertEqual(p['keywords'],[])
            self.assertNotIn('n/a',p['keywords'])
        counts=Counter(k for p in self.papers for k in set(p['normalized_keywords']))
        self.assertEqual(dict(counts),self.data['keywords'])
        self.assertEqual(counts['large language models'],35)

    def test_cluster_counts_and_scopes(self):
        for key,groups in [('topic',self.data['topics']),('theme',self.data['themes'])]:
            counts=Counter(p[key] for p in self.papers)
            self.assertEqual(sum(t['count'] for t in groups),213)
            self.assertEqual({t['id']:t['count'] for t in groups},dict(counts))
        self.assertTrue(all(p['agentic'] for p in self.papers if p['agent_security']))
        self.assertFalse(self.lookup['6AoLFsAbUkzV9Nt5Oi823Z']['agent_security'])
        self.assertTrue(self.lookup['6AoLFsAbUkzV9Nt5Oi823Z']['agentic'])

    def test_research_sources_and_sok_units(self):
        r=self.data['research'];source_ids={s['id'] for s in r['sources']}
        for opportunity in r['opportunities']:
            self.assertTrue(set(opportunity['papers'])<=set(self.lookup))
            self.assertTrue(set(opportunity['sources'])<=source_ids)
        s=r['sok']
        self.assertEqual(sum(c['attacks'] for c in s['classes']),s['attacks'])
        self.assertEqual(s['assessed']+s['not_assessed'],s['relationships'])
        self.assertEqual(s['strong']+s['partial']+s['limited'],s['assessed'])


if __name__=='__main__':unittest.main()
