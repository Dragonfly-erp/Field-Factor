"""Reproduce source holdout diagnostics without private data or network."""
import json
from reference import load_cards
from method_reference import holdout_diagnostics,leave_context_out

if __name__=='__main__':
    m=load_cards()
    ids=['ref.rape.roques2016.table4','ref.soy.prochazka2026.table3',
         'ref.pea.mills2024.table3.N0S0','ref.buckwheat.berdin.fig1-2',
         'ref.wheat.vinyukov2025.table2']
    data={'interpolation_diagnostics':[holdout_diagnostics(m[i]) for i in ids],
          'context_transfer_stress_tests':[
              leave_context_out(m['ref.rape.roques2016.table4'],'Excalibur',80,40),
              leave_context_out(m['ref.wheat.vinyukov2025.table2'],'Вежа',450,250)],
          'full_M3_pass':False,'farm_external_validation':'NOT_RUN'}
    print(json.dumps(data,ensure_ascii=False,indent=2))
