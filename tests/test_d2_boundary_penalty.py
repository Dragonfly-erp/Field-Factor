import unittest,math
from unittest.mock import patch
from app.core.напрями.розрахунок_сівби import Evaluator
from app.core.напрями import профіль_сівби as profiles, проєкція_сівби as projection

class D2BoundaryPenalty(unittest.TestCase):
    def test_public_projection_keeps_extension_without_hidden_dates(self):
        block={'cells':{'S_external':{'state':'COMPUTED_CONDITIONAL_LOW','value_t_ha':-.7,'value_uah_per_ha':-5000,'response_extension_rule':'D2_LOW_BOUNDARY_PENALTY_V1'}}}
        public=projection.проєкція(block)
        self.assertTrue(projection.перевірити_приватність(public)['passed'])
        self.assertEqual(public['cells']['S_external']['response_extension_rule'],'D2_LOW_BOUNDARY_PENALTY_V1')
        self.assertIn('штраф обмежено',public['cells']['S_external']['reason_text'])

    def test_original_interpolation_and_all_severities_unchanged(self):
        e=Evaluator()
        for crop,p in e.P.items():
            for side in ('early','late'):
                nodes=[0]+p[side]
                for d in (0,.5,3.5,7,10.5,14,17.5,20.5,21):
                    i=min(int(d//7),2);expected=nodes[i]+(nodes[i+1]-nodes[i])*(d-i*7)/7
                    for severity,factor in [('low',0),('central',1),('high',2)]:
                        self.assertAlmostEqual(e.L(crop,side,d,severity),expected*factor)
        self.assertEqual(e.boundary_penalty_calls,0)

    def test_hold_boundary_not_linear_extrapolation(self):
        e=Evaluator()
        for crop in e.P:
            for side in ('early','late'):
                for severity in ('low','central','high'):
                    for d in (21.01,22,50,100):
                        self.assertEqual(e.L(crop,side,d,severity),e.L(crop,side,21,severity))
        for d in (-1,None,float('nan'),float('inf')):
            with self.assertRaisesRegex(ValueError,'OUT_OF_EXPERT_DOMAIN'):e.L('WHEAT_W','late',d)
        with self.assertRaisesRegex(ValueError,'DOMAIN_NOT_COVERED'):e.q('WHEAT_W','2025-12-20',[240,250,260,270])

    def test_unapproved_or_changed_package_cannot_use_extension(self):
        bundle=profiles.погоджені_числа();bundle=dict(bundle,rules_sha256='changed')
        with patch.object(profiles,'погоджені_числа',return_value=bundle):e=Evaluator()
        self.assertFalse(e.boundary_penalty_enabled)
        with self.assertRaisesRegex(ValueError,'OUT_OF_EXPERT_DOMAIN'):e.L('WHEAT_W','late',22)
        self.assertEqual(e.L('WHEAT_W','late',21),.1)

    def test_approved_wheat_examples_use_ratio_not_percent_of_actual(self):
        e=Evaluator();q=1-e.L('WHEAT_W','late',23)
        self.assertAlmostEqual(e.S_relative(6.44,q,1)*7500,-5366.6666667,places=5)
        self.assertAlmostEqual(e.S_relative(3.58,q,1)*7500,-2983.3333333,places=5)

if __name__=='__main__':unittest.main()
