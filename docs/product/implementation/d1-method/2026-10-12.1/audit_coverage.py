"""Read-only input coverage. python audit_coverage.py <compiled-data-directory>

Requires fields_all.json, agronomy.json, yields_all.json. Emits aggregates only.
Does NOT assess identity resolution, causal adequacy or executable-model coverage.
The denominator includes recorded positive 2026 yields; not all 2026 is future.
"""
import json
import math
import sys
from collections import Counter
from pathlib import Path


def numeric(x):
    return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)


def key(x):
    return (x["field_id"],x["рік"],x["культура"])


def audit(fields, operations, yields):
    duplicate_counts={"fields":len(fields)-len({x["field_id"] for x in fields}),
                      "operations":len(operations)-len({key(x) for x in operations}),
                      "yields":len(yields)-len({key(x) for x in yields})}
    if any(duplicate_counts.values()):
        raise ValueError("Duplicate grain: resolve before join; no first-row-wins")
    area={x["field_id"]:x["площа_га"] for x in fields}
    op={key(x):x for x in operations}
    totals=dict(all_rows=len(yields),harvest_yield_rows=0,operations=0,rate=0,genotype=0,
                area_field_years=0.,rate_area=0.,genotype_area=0.,sown_count=0,sown_count_area=0.)
    groups={}
    years=Counter()
    no_harvest_date=0
    missing_area_rows=0
    for y in yields:
        if not numeric(y.get("врожайність_ц_га")) or y["врожайність_ц_га"]<=0:
            continue
        crop=y["культура"]
        if y["field_id"] not in area:
            raise ValueError("Unmatched field: cannot silently reduce area denominator")
        ha=area[y["field_id"]]
        area_known=numeric(ha) and ha>0
        if not area_known:
            missing_area_rows+=1
        o=op.get(key(y),{})
        has_rate=numeric(o.get("норма_висіву")) and o["норма_висіву"]>0
        has_genotype=isinstance(o.get("гібрид"),str) and bool(o["гібрид"].strip())
        count_unit=has_rate and o.get("одиниця")=="тис. шт/га"
        g=groups.setdefault(crop,dict(yield_rows=0,area_field_years=0.,operations=0,rate=0,
             genotype=0,sown_count=0,rate_area=0.,genotype_area=0.,units={}))
        g["yield_rows"]+=1
        if area_known:
            g["area_field_years"]+=ha
        for name,flag in [("operations",bool(o)),("rate",has_rate),("genotype",has_genotype),("sown_count",count_unit)]:
            g[name]+=int(flag)
            totals[name]+=int(flag)
        if has_rate:
            if area_known:
                g["rate_area"]+=ha
                totals["rate_area"]+=ha
            unit=o.get("одиниця") or "UNSPECIFIED"
            g["units"][unit]=g["units"].get(unit,0)+1
        if has_genotype and area_known:
            g["genotype_area"]+=ha
            totals["genotype_area"]+=ha
        if count_unit and area_known:
            totals["sown_count_area"]+=ha
        totals["harvest_yield_rows"]+=1
        if area_known:
            totals["area_field_years"]+=ha
        years[str(y["рік"])]+=1
        no_harvest_date+=not bool(y.get("дата_збирання"))
    return {"grain":"field_id x year x crop", "totals":totals,"by_crop":groups,
            "positive_yield_records_by_year":dict(sorted(years.items())),
            "positive_yield_missing_harvest_date":no_harvest_date,
            "positive_yield_missing_area":missing_area_rows,
            "area_denominator_role":"known-area subset only; never complete farm area coverage",
            "duplicate_counts":duplicate_counts,
            "limitations":["declared registry areas, not a contour audit",
                           "genotype string presence is not identity resolution",
                           "count-unit presence is not biological-basis compatibility",
                           "input presence is not numeric-model coverage"]}


if __name__=="__main__":
    p=Path(sys.argv[1])
    arrays=[json.loads((p/name).read_text()) for name in ("fields_all.json","agronomy.json","yields_all.json")]
    print(json.dumps(audit(*arrays),ensure_ascii=False,indent=2))
