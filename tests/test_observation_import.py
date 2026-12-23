"""Offline teacher workflow. Provenance is informational, never a grade."""
import json
from pathlib import Path
import tempfile
import unittest

from inkui.adapters.education_observations import read_observations


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.file = Path(temp.name) / 'observations.json'
        self.data = {'format':'orgo.education-reviewed-evidence/1', 'mission_id':'demo',
                     'course_id':None, 'automatic_grade':False, 'items':[
                         {'review':'teacher_accepted','observation':'Bien','role':'artiste',
                          'step_id':'phase-1','curriculum_ids':[]}]}

    def load(self, **updates):
        self.file.write_text(json.dumps({**self.data, **updates}), encoding='utf-8-sig')
        return read_observations(self.file)

    def test_keep_provenance_and_legacy_shape(self):
        legacy = self.load()
        self.assertNotIn('session_id', legacy)
        a = self.load(session_id='s1', source_version='2.0', revision=0)
        b = self.load(session_id='s2', source_version='2.0', revision=0)
        self.assertNotEqual(a, b)
        self.assertEqual(a['revision'], 0)
        self.assertEqual(b['source_version'], '2.0')
        self.assertEqual(a['items'], b['items'])
        self.assertIsNone(b['grade'])
        self.assertFalse(b['automatic_grade'])

    def test_batch_metadata_is_preserved_but_unrelated_fields_are_discarded(self):
        self.data.update(session_id='s1', source_version='2.0', revision=1)
        batch = {'number':1,'count':2,'total_items':2}
        result = self.load(batch={**batch,'name':'omit'}, note='omit')
        self.assertEqual(result['batch'], batch)
        self.assertNotIn('note',result)
        for invalid in ({'number':3}, {'count':True}, {'total_items':1}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                self.load(batch={**batch, **invalid})

    def test_reader_limits_and_review(self):
        for changes in ({'items':self.data['items']*81}, {'revision':True},
                        {'automatic_grade':True}, {'session_id':None}, {'note':'a'*400000},
                        {'items':[{**self.data['items'][0],'review':'pending'}]},
                        {'batch':{'number':1,'count':2,'total_items':2}}):
            with self.assertRaises(ValueError):
                self.load(**changes)
