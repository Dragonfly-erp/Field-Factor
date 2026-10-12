"""Private read-only applicability screen. Emits aggregate counts, never identities.

python audit_m2.py <directory containing agronomy.json and yields_all.json>
This is NOT the production producer, nor a farm-yield prediction.
"""
import json, sys
from pathlib import Path
from collections import Counter
from reference import finite, mass_to_sown_range, load_cards
from method_reference import identity_key, convert_count

CROPS={'Кукурудза на зерно':'maize','Пшениця озима':'winter_wheat',
       'Ріпак озимий':'winter_oilseed_rape','Соя':'soybean','Соняшник':'sunflower',
       'Жито озиме':'winter_rye','Горох':'pea','Гречка':'buckwheat'}

def key(r):return (r['field_id'],r['рік'],r['культура'])

def audit(operations,yields):
    if len(operations)!=len({key(r) for r in operations}):raise ValueError('Duplicate operation grain')
    if len(yields)!=len({key(r) for r in yields}):raise ValueError('Duplicate yield grain')
    op={key(r):r for r in operations}
    models=list(load_cards().values())
    priors=json.loads(Path(__file__).with_name('bridge_assumptions.json').read_text())['priors']
    out={}; total=Counter(); dates=Counter()
    for y in yields:
        if not finite(y.get('врожайність_ц_га')) or y['врожайність_ц_га']<=0:continue
        crop=CROPS.get(y['культура'])
        if not crop:raise ValueError('Unmapped positive-yield crop')
        g=out.setdefault(crop,Counter());g['positive_yield_records']+=1;total['positive_yield_records']+=1
        o=op.get(key(y))
        if o is None:g['no_matching_operation']+=1;continue
        g['matching_operations']+=1
        if o.get('дата_посіву'):g['sowing_date_present']+=1
        dates[str(o.get('джерело_дати_посіву'))]+=1
        gid=identity_key(o.get('гібрид'))
        if gid:g['genotype_string_present']+=1
        ids={identity_key(r[0]) for m in models if m['crop']==crop for c in m['contexts'].values() for r in c['rows']}
        if gid and gid in ids:g['exact_normalized_source_identity_matches']+=1
        rate=o.get('норма_висіву'); unit=o.get('одиниця')
        if not finite(rate) or rate<=0:g['no_positive_numeric_rate']+=1;continue
        g['recorded_rates']+=1
        if unit=='тис. шт/га':
            n=convert_count(rate,'thousand_seeds/ha');rng=[n,n];g['count_unit_conversions']+=1
        elif unit=='кг/га' and crop in priors:
            lo,hi=priors[crop]['tsw_g']
            rng=mass_to_sown_range(rate,lo,hi,assumption_id='TSW_SCENARIO_'+crop)['range']
            g['mass_to_count_LOW_scenarios']+=1
        else:g['unresolved_units']+=1;continue
        g['numeric_count_or_range_computed']+=1
        # Mechanical source-range screening only; biological basis and identity
        # are deliberately NOT waived by these counts.
        ranges=[]
        for m in models:
            if m['crop']!=crop or 'RATE' not in m['components']:continue
            factor=.0001 if m['basis'].endswith('PER_HA') else 1.
            for c in m['contexts'].values():
                for name in {r[0] for r in c['rows']}:
                    xs=[r[1]*factor for r in c['rows'] if r[0]==name and finite(r[1])]
                    if len(xs)>=2:ranges.append((min(xs),max(xs)))
        full=any(lo<=rng[0] and hi>=rng[1] for lo,hi in ranges)
        overlap=any(max(lo,rng[0])<=min(hi,rng[1]) for lo,hi in ranges)
        g['source_numeric_span_full' if full else 'source_numeric_span_partial' if overlap else 'outside_all_source_numeric_spans']+=1
    for g in out.values():
        g.setdefault('exact_normalized_source_identity_matches',0)
    return {'version':'2026-10-12.2','source_repo':'Dragonfly-erp/Field-Factor-Data',
        'source_commit':'114d19b8951a2a95d63bfdfe33d64002a035f601','grain':'field x year x crop with positive recorded yield',
        'by_crop':out,'sowing_date_source_counts_on_matched_positive_yields':dates,
        'source_span_counts_are_model_coverage':False,'identity_rule':'NFKC + casefold + whitespace only; no fuzzy or unverified aliases',
        'product_numeric_coverage':'NOT_RUN','private_identifiers_exported':False,
        'limitations':['TSW scenarios are explicit LOW assumptions, not measured seed lots',
            'Mass arithmetic is conditional on clean-seed mass; farm purity/coating basis is not established here',
            'Numerical span can match while biological basis, genotype and transfer all fail',
            'No qualified farm-transfer receipt exists in this method package',
            'Missing historical operations are not fabricated; future scenarios remain separate']}

if __name__=='__main__':
    p=Path(sys.argv[1]);ops=json.loads((p/'agronomy.json').read_text());ys=json.loads((p/'yields_all.json').read_text())
    print(json.dumps(audit(ops,ys),ensure_ascii=False,indent=2))
