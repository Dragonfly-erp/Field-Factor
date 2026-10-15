"""Independent acceptance examples; distinct from statistical validity tests."""
import unittest
from reference import load_cards,compare,mass_to_sown_range,joint,money,payload
from method_reference import (convert_count,identity_key,propagate_seed_basis,
    interpolate,range_contrast,holdout_diagnostics,leave_context_out)

M=load_cards()
def calc(id,c,g,a,b,component='RATE',g2=None):
    m=M[id]
    return compare(m,{'genotype':g,'rate':a},{'genotype':g2 or g,'rate':b},c,
        m['basis'],component,'FIXED_COMPARISON','Chosen before response evaluation')['delta_y_t_ha']

class NewSourceCases(unittest.TestCase):
    def test_wheat_year_sign_changes(self):
        m='ref.wheat.spink1999.table1'
        self.assertAlmostEqual(calc(m,'1997','ABBOT',320,80),1.)
        self.assertAlmostEqual(calc(m,'1998','ABBOT',320,80),-.1)
    def test_rape_context_changes_fixed_pair(self):
        m='ref.rape.roques2016.table4'
        self.assertAlmostEqual(calc(m,'HM11','Excalibur',80,40),.72)
        self.assertAlmostEqual(calc(m,'HM12','Excalibur',80,40),-.14)
    def test_rape_genotype_depends_on_rate(self):
        m='ref.rape.roques2016.table4'
        self.assertAlmostEqual(calc(m,'RM12','Excalibur',40,40,'GENOTYPE','Castille'),.59)
        self.assertAlmostEqual(calc(m,'RM12','Excalibur',160,160,'GENOTYPE','Castille'),-.78)
    def test_soy_dm_contrast_not_proven_gain(self):
        m='ref.soy.prochazka2026.table3'
        self.assertAlmostEqual(calc(m,'2023','Tertia',60,60,'GENOTYPE','Satelia'),.746)
        self.assertAlmostEqual(calc(m,'2024','Tertia',60,60,'GENOTYPE','Satelia'),-.041)
        self.assertEqual(M[m]['output_metric'],'SEED_T_DM_HA')
        self.assertIn('NO_PROVEN',M[m]['inference_limit'])
    def test_soy_actual_rate_matters(self):
        m='ref.soy.prochazka2026.table3'
        self.assertAlmostEqual(calc(m,'2023','Tertia',60,40),.297)
        self.assertAlmostEqual(calc(m,'2023','Tertia',80,40),-.300)
    def test_pea_rate(self):
        self.assertAlmostEqual(calc('ref.pea.mills2024.table3.N0S0','N0S0','AAC Lacombe',125,75),1.163)
    def test_pea_genotype_depends_on_rate(self):
        m='ref.pea.mills2024.table3.N0S0'
        self.assertAlmostEqual(calc(m,'N0S0','AAC Lacombe',75,75,'GENOTYPE','CDC Raezer'),-.186)
        self.assertAlmostEqual(calc(m,'N0S0','AAC Lacombe',125,125,'GENOTYPE','CDC Raezer'),.830)
    def test_buckwheat_rate_and_joint(self):
        m='ref.buckwheat.berdin.fig1-2'
        self.assertAlmostEqual(calc(m,'row15','Ювілейна 100',350,300),-.14)
        self.assertAlmostEqual(calc(m,'row45','Слобожанка',200,250),.11)
        j=joint(1.37,1.46,1.74,1.68)
        self.assertAlmostEqual(j['interaction'],-.15)
        self.assertAlmostEqual(j['joint'],.31)
    def test_buckwheat_genotype_year(self):
        m='ref.buckwheat.poltoretsky2012.table1'
        self.assertAlmostEqual(calc(m,'2009-row15','Єлєна',300,300,'GENOTYPE','Амазонка'),.08)
        self.assertAlmostEqual(calc(m,'2011-row15','Єлєна',300,300,'GENOTYPE','Амазонка'),-.01)
    def test_wheat_ukraine_year_contrast(self):
        m='ref.wheat.vinyukov2025.table2'
        self.assertAlmostEqual(calc(m,'2023','Вежа',450,250),2.1)
        self.assertAlmostEqual(calc(m,'2024','Вежа',450,250),-1.6)
    def test_all_16_slots_have_source_route(self):
        self.assertEqual(len({(m['crop'],c) for m in M.values() for c in m['components']}),16)
    def test_no_duplicate_arms(self):
        for m in M.values():
            for c in m['contexts'].values():
                self.assertEqual(len(c['rows']),len({(r[0],r[1]) for r in c['rows']}))
    def test_dry_matter_label_and_money_gate(self):
        m=M['ref.soy.prochazka2026.table3']
        r=compare(m,{'genotype':'Tertia','rate':60},{'genotype':'Tertia','rate':40},'2023',m['basis'],'RATE','DM_CASE','fixed')
        self.assertIn('сухої речовини',payload(r)['display_text'])
        self.assertIsNone(money(r,{'uah_per_t':10000})['delta_gross_uah_ha'])

class UnitAndMissingDataCases(unittest.TestCase):
    def test_thousands_and_millions(self):
        self.assertAlmostEqual(convert_count(500,'thousand_seeds/ha'),50)
        self.assertAlmostEqual(convert_count(3,'million_seeds/ha'),300)
    def test_mass_retains_original(self):
        r=mass_to_sown_range(200,35,50,assumption_id='EXPERT_RANGE')
        self.assertEqual(r['original_kg_ha'],200)
        self.assertAlmostEqual(r['range'][0],400)
        self.assertAlmostEqual(r['range'][1],571.4285714285714)
        self.assertFalse(r['is_measured_seed_count'])
    def test_no_default_germination(self):
        self.assertEqual(propagate_seed_basis([400,500],count_basis='COUNTED_SEEDS')['reason'],'MISSING_OR_INVALID_GERMINATION')
    def test_conditional_emergence_math(self):
        r=propagate_seed_basis([100,100],[.9,.9],None,[.8,.8],target='ESTABLISHED',count_basis='COUNTED_SEEDS')
        self.assertAlmostEqual(r['range'][0],72)
    def test_bad_basis_and_probability(self):
        self.assertIsNone(propagate_seed_basis([100,100],[90,95],count_basis='COUNTED_SEEDS')['range'])
        self.assertIsNone(propagate_seed_basis([100,100],target='UNKNOWN')['range'])
    def test_no_double_purity_correction(self):
        self.assertAlmostEqual(propagate_seed_basis([100,100],[.9,.9],count_basis='COUNTED_SEEDS')['range'][0],90)
        self.assertEqual(propagate_seed_basis([100,100],[.9,.9],[.95,.95],count_basis='COUNTED_SEEDS')['reason'],'PURITY_ALREADY_ACCOUNTED_FOR_IN_SEED_COUNT')
    def test_bulk_mass_needs_explicit_purity(self):
        self.assertIsNone(propagate_seed_basis([100,100],[.9,.9],count_basis='BULK_MASS_EQUIVALENT')['range'])
        r=propagate_seed_basis([100,100],[.9,.9],[.95,.95],count_basis='BULK_MASS_EQUIVALENT')
        self.assertAlmostEqual(r['range'][0],85.5)
        self.assertEqual(propagate_seed_basis([100,100],[.9,.9])['reason'],'MISSING_OR_INVALID_COUNT_BASIS')
    def test_no_fuzzy_identity(self):
        self.assertNotEqual(identity_key('P9494'),identity_key('P 9494'))
        self.assertNotEqual(identity_key('satelia + tertia'),identity_key('satelia'))
        self.assertEqual(identity_key('  SATELIA  '),'satelia')
    def test_nonmonotone_range_checks_internal_knots(self):
        r=range_contrast([(10,1),(20,3),(30,1)],[10,30],10)
        self.assertEqual(r['range'],[0,2])
        self.assertFalse(r['farm_admitted'])
    def test_no_domain_clipping(self):
        self.assertIsNone(range_contrast([(10,1),(20,3)],[5,15],10)['range'])
        self.assertIsNone(interpolate([(10,1),(20,3)],21))
    def test_holdout_is_not_calibration_pass(self):
        r=holdout_diagnostics(M['ref.rape.roques2016.table4'])
        self.assertEqual(r['n_held_arms'],54)
        self.assertGreater(r['max_abs_error'],0)
        self.assertFalse(r['interpolation_automatically_accepted'])
    def test_unconditional_context_envelope_fails(self):
        r=leave_context_out(M['ref.rape.roques2016.table4'],'Excalibur',80,40)
        self.assertEqual(r['total'],8)
        self.assertLess(r['covered'],r['total'])

if __name__=='__main__':unittest.main(verbosity=2)
