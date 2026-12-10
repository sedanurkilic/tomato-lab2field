import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))


class JournalTests(unittest.TestCase):
    def test_rejects_second_reservation_without_validated_failure(self):
        from generate_plantdoc_semantics import replay
        cohort=[{'source_image_id':'plantdoc_a','neutral_id':'pd_eval_00001'}]
        reserved={'event':'reserved','source_image_id':'plantdoc_a','neutral_id':'pd_eval_00001','attempt':1,'protocol_sha256':'p','request_sha256':'a'*64}
        self.assertEqual(len(replay(cohort,[reserved],'p')['plantdoc_a']),1)
        with self.assertRaises(ValueError): replay(cohort,[reserved,dict(reserved,attempt=2)],'p')
        with self.assertRaises(ValueError): replay(cohort,[dict(reserved,neutral_id='pd_eval_00002')],'p')

    def test_only_completed_failed_validation_permits_retry(self):
        from generate_plantdoc_semantics import replay
        from run_pv_vlm_description_structured_pilot import parse_and_validate
        import json
        cohort=[{'source_image_id':'plantdoc_a','neutral_id':'pd_eval_00001'}]
        base={'source_image_id':'plantdoc_a','neutral_id':'pd_eval_00001','attempt':1,'protocol_sha256':'p'}
        reservation=dict(base,event='reserved',request_sha256='a'*64)
        text=' '.join(['green']*151)
        fields={k:text if k=='overall_summary' else 'leaf' for k in ('color_pattern','lesions_spots','center_border_internal_pattern','distribution','surface_deformation','overall_summary')}
        raw=json.dumps(fields)
        response=dict(base,event='response',model_version='gpt-4.1-mini-2025-04-14',completed=True,raw_response=raw)
        validation=dict(base,event='validation',validation=parse_and_validate(raw))
        self.assertFalse(validation['validation']['validation_pass'])
        second=dict(reservation,attempt=2)
        self.assertEqual(len(replay(cohort,[reservation,response,validation,second],'p')['plantdoc_a']),2)
        with self.assertRaises(ValueError): replay(cohort,[reservation,response,dict(validation,validation={'validation_pass':True}),second],'p')
