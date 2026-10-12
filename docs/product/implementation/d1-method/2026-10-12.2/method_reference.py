"""Independent method utilities and diagnostics. Never a production engine.

Interpolation is an EXPERIMENTAL hypothesis evaluated by holdout_diagnostics.
It does not grant farm transfer. A range of scenarios is not a prediction CI.
"""
import math
import unicodedata
from statistics import mean, median
from reference import finite


def identity_key(value):
    if not isinstance(value, str):
        return None
    # Case/Unicode/whitespace only. No fuzzy match, transliteration or token loss.
    return ' '.join(unicodedata.normalize('NFKC', value).casefold().split()) or None


def convert_count(value, unit):
    if not finite(value) or value <= 0:
        return None
    factors={'seeds/m2':1.,'thousand_seeds/ha':.1,'million_seeds/ha':100.,'seeds/ha':.0001}
    return value*factors[unit] if unit in factors else None


def propagate_seed_basis(sown_range, germination_range=None, purity_range=None,
                         emergence_of_viable_range=None, target='GERMINABLE',
                         count_basis=None):
    """Never invent percentages. Emergence is conditional on viable seed.

    A supplied total-emergence fraction must not also be multiplied by germination.
    Caller must distinguish these quantities before invoking this utility.
    COUNTED_SEEDS is already a count of crop seeds (including a clean-seed-mass
    conversion); a mass-purity correction must not be applied again.
    BULK_MASS_EQUIVALENT requires a supported pure-seed mass fraction first.
    """
    if target not in ('SOWN','GERMINABLE','ESTABLISHED'):
        return {'range':None,'reason':'UNSUPPORTED_BASIS'}
    def valid(r, probability=False):
        return (isinstance(r,(list,tuple)) and len(r)==2 and
                all(finite(x) and x>0 for x in r) and r[0]<=r[1] and
                (not probability or r[1]<=1))
    if not valid(sown_range):
        return {'range':None,'reason':'INVALID_SOWN_RANGE'}
    if count_basis not in ('COUNTED_SEEDS','BULK_MASS_EQUIVALENT'):
        return {'range':None,'reason':'MISSING_OR_INVALID_COUNT_BASIS'}
    ans=list(sown_range)
    if count_basis=='BULK_MASS_EQUIVALENT':
        if not valid(purity_range,True):
            return {'range':None,'reason':'MISSING_OR_INVALID_PURITY'}
        ans=[ans[0]*purity_range[0],ans[1]*purity_range[1]]
    elif purity_range is not None:
        return {'range':None,'reason':'PURITY_ALREADY_ACCOUNTED_FOR_IN_SEED_COUNT'}
    if target=='SOWN':return {'range':ans,'reason':'CALCULATED','interval_role':'INPUT_SCENARIO_RANGE'}
    for name,r in [('germination',germination_range)]:
        if not valid(r,True):return {'range':None,'reason':'MISSING_OR_INVALID_'+name.upper()}
        ans=[ans[0]*r[0],ans[1]*r[1]]
    if target=='ESTABLISHED':
        r=emergence_of_viable_range
        if not valid(r,True):return {'range':None,'reason':'MISSING_OR_INVALID_CONDITIONAL_EMERGENCE'}
        ans=[ans[0]*r[0],ans[1]*r[1]]
    return {'range':ans,'reason':'CALCULATED','interval_role':'INPUT_SCENARIO_RANGE'}


def series(model, context, genotype):
    return sorted((float(x),float(y)) for g,x,y in model['contexts'][context]['rows']
                  if g==genotype and finite(x) and finite(y))


def interpolate(points, x):
    if (not finite(x) or len(points)<2 or len({a for a,b in points})!=len(points)
            or not all(finite(a) and finite(b) for a,b in points)):
        return None
    points=sorted(points)
    if x<points[0][0] or x>points[-1][0]:return None
    for a,y in points:
        if x==a:return y
    for (a,ya),(b,yb) in zip(points,points[1:]):
        if a<x<b:return ya+(yb-ya)*(x-a)/(b-a)
    return None


def range_contrast(points, a_range, b):
    """All internal knots are extrema candidates; endpoint-only ranges are wrong."""
    if (not isinstance(a_range,(list,tuple)) or len(a_range)!=2
            or not all(finite(x) for x in a_range) or a_range[0]>a_range[1]):
        return {'range':None,'reason':'INVALID_RANGE'}
    lo,hi=a_range
    if interpolate(points,lo) is None or interpolate(points,hi) is None or interpolate(points,b) is None:
        return {'range':None,'reason':'OUTSIDE_SOURCE_DOMAIN; NO_CLIPPING'}
    candidates=[lo,hi]+[x for x,y in points if lo<x<hi]
    ys=[interpolate(points,x)-interpolate(points,b) for x in candidates]
    return {'range':[min(ys),max(ys)],'reason':'EXPERIMENTAL_INTERPOLATION_ONLY',
            'evaluated_rates':sorted(set(candidates)),
            'interval_role':'SCENARIO_ENVELOPE_NOT_CONFIDENCE_INTERVAL',
            'farm_admitted':False}


def holdout_diagnostics(model):
    """Leave one interior treatment out, predict from remaining neighbours.

    Tests interpolation of source means, not external farm validity. Not a PASS gate.
    """
    errors=[]
    for context in model['contexts']:
        genotypes=sorted({r[0] for r in model['contexts'][context]['rows']})
        for g in genotypes:
            pts=series(model,context,g)
            for i in range(1,len(pts)-1):
                x,y=pts[i];pred=interpolate(pts[:i]+pts[i+1:],x)
                if pred is not None:errors.append({'context':context,'genotype':g,'held_rate':x,
                    'observed':y,'predicted':pred,'error':pred-y})
    a=[abs(r['error']) for r in errors]
    return {'model_id':model['id'],'n_held_arms':len(a),
            'mae':mean(a) if a else None,'median_abs_error':median(a) if a else None,
            'max_abs_error':max(a) if a else None,
            'rmse':math.sqrt(mean(x*x for x in a)) if a else None,
            'unit':model['output_metric'],'rows':errors,
            'farm_validation':False,'interpolation_automatically_accepted':False}


def leave_context_out(model, genotype, a, b):
    contrasts={}
    for c in model['contexts']:
        pts=dict(series(model,c,genotype))
        if a in pts and b in pts:contrasts[c]=pts[a]-pts[b]
    cases=[]
    for held,value in contrasts.items():
        training=[v for c,v in contrasts.items() if c!=held]
        if not training:continue
        cases.append({'held_context':held,'observed_contrast':value,
                      'other_context_envelope':[min(training),max(training)],
                      'inside_envelope':min(training)<=value<=max(training)})
    return {'model_id':model['id'],'genotype':genotype,'A':a,'B':b,
            'covered':sum(r['inside_envelope'] for r in cases),'total':len(cases),
            'cases':cases,'interpretation':'Descriptive stress test; no climate-conditioned prediction or calibrated coverage probability'}
