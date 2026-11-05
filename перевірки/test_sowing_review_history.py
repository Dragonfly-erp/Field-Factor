import copy
import json
from pathlib import Path
import tempfile
import unittest
from app.core.напрями import історія_перегляду as review, історія_оцінок as archive, api


class ReviewHistoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='ff_review_')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.event = dict(production_event_id='SYNTH_EVENT', farm_id='SYNTH_FARM',
            canonical_field_id='SYNTH_FIELD', crop='Соя', harvest_season=2025)
        self.payload = dict(farm='SYNTH_FARM', canonical_field_id='SYNTH_FIELD',
            shared_selection={'events': [self.event]}, historical_portrait={'terminal_event_count': 1},
            seasons=[{'season': 2025, 'd1': 123, 'd2': -456, 'y4': 789}], data_snapshot_id='SYNTH_SNAPSHOT')
        self.row = dict(review_id='PRIVATE proposal 2025-05-18', farm_id='SYNTH_FARM',
            canonical_field_id='SYNTH_FIELD', stage='OBSERVED_CANDIDATE', event_ids=['SYNTH_EVENT'],
            sources=[{'source_id':'PRIVATE journal source', 'sha256':'a'*64}],
            candidate_windows=['2025-05-18', '2025-05-25'], private_notes='PRIVATE notes')

    def write(self, rows=None, **changes):
        path=review.source_path(self.root,'SYNTH_FARM');path.parent.mkdir(parents=True,exist_ok=True)
        carrier=dict(schema=review.SCHEMA,farm_id='SYNTH_FARM',records=rows if rows is not None else [self.row])
        carrier.update(changes);path.write_text(json.dumps(carrier),encoding='utf8');return path

    def project(self):
        review.attach(self.root,'SYNTH_FARM',{'SYNTH_FIELD':self.payload})
        return self.payload['historical_portrait']['review_history']

    def test_H11_candidate_and_sources_persist_without_profile_or_money_changes(self):
        path=self.write();original=path.read_bytes();before=copy.deepcopy(self.payload['seasons'])
        result=self.project();self.assertEqual(result['state'],'AVAILABLE')
        self.assertEqual(result['records'][0]['supporting_events'],[self.event])
        self.assertEqual(result['records'][0]['source_references'],['a'*64])
        self.assertEqual(self.payload['seasons'],before);self.assertEqual(path.read_bytes(),original)
        self.assertNotIn('PRIVATE',json.dumps(self.payload));self.assertNotIn('candidate_windows',json.dumps(self.payload))
        self.assertNotIn('2025-05-18',json.dumps(self.payload))
        self.assertFalse(result['profile_activation_performed']);self.assertFalse(result['past_assessments_recomputed'])
        descriptor=archive.save(self.root,'SYNTH_FARM','SYNTH_SNAPSHOT',{'SYNTH_FIELD':self.payload})
        self.row['stage']='METHOD_OWNER_DECISION';self.write();self.project()
        old,_=archive.read(self.root,'SYNTH_FARM','SYNTH_FIELD',descriptor['revision_id'])
        self.assertEqual(old['historical_portrait']['review_history']['records'][0]['recorded_stage'],'OBSERVED_CANDIDATE')
        self.assertEqual(self.payload['seasons'],before)

    def test_no_evidence_is_not_a_numeric_blocker(self):
        self.assertEqual(self.project()['state'],'NO_EVIDENCE')
        self.assertEqual(self.payload['seasons'][0]['d2'],-456)

    def test_foreign_farm_and_field_never_leak(self):
        self.write([dict(self.row,canonical_field_id='OTHER'),dict(self.row,farm_id='OTHER')])
        result=self.project();self.assertEqual(result['state'],'NO_EVIDENCE');self.assertEqual(result['unresolved_record_count'],0)
        self.write(farm_id='OTHER');self.assertEqual(self.project()['state'],'REVIEW_HISTORY_INVALID')

    def test_bad_links_duplicate_identity_and_untrusted_stage_are_quarantined(self):
        for change in ({'event_ids':['OTHER']},{'sources':[]},{'stage':['VERSION_ACTIVATION']},{'stage':'AUTO_APPROVED'}):
            with self.subTest(change=change):
                self.write([dict(self.row,**change)]);result=self.project()
                self.assertEqual(result['records'],[]);self.assertEqual(result['unresolved_record_count'],1)
        self.write([self.row,self.row]);self.assertEqual(self.project()['unresolved_record_count'],2)

    def test_carrier_changes_invalidate_only_own_farm_source_cache(self):
        before=api._стан_входів_екрана(self.root,'SYNTH_FARM');other=api._стан_входів_екрана(self.root,'OTHER')
        self.write();self.assertNotEqual(before,api._стан_входів_екрана(self.root,'SYNTH_FARM'))
        self.assertEqual(other,api._стан_входів_екрана(self.root,'OTHER'))

    def test_invalid_carrier_does_not_erase_current_numbers(self):
        path=self.write();path.write_bytes(b'{invalid')
        self.assertEqual(self.project()['state'],'REVIEW_HISTORY_INVALID')
        self.assertEqual(self.payload['seasons'][0]['d1'],123)
        self.assertEqual(self.payload['seasons'][0]['d2'],-456)


if __name__ == "__main__":
    unittest.main()
