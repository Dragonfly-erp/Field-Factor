# FieldFactor · Screen 03 · readiness audit of field cards

Status: IMPLEMENTED / DATA AUDIT

Date: 2026-10-05

Scope: `Агроінвест` · 133 product fields. This is a coverage audit, not a
causal diagnosis and not a planning output.

## What is now available to the field card

| Layer | Coverage | How the card must use it |
| --- | ---: | --- |
| Product field card | 133 / 133 | Always available. A missing layer never removes a field. |
| Historical yield | 132 / 133 | Historical level and stability only. |
| Crop-specific weather context | 132 / 132 fields with yield history | The weather builder now includes maize, soybean, sunflower, buckwheat, pea, winter wheat, winter rapeseed and winter rye. |
| Operational signals | 22 / 133 | Partial operational history, not a complete journal. |
| Deep soil / operational profile | 22 / 133 | Detailed factor reading is allowed, with every limit shown. |

The one field without completed yield history stays in the navigator and has a
data-card state. It does not receive an historical conclusion.

## Crop-weather correction

Before the correction, detailed weather rows existed for five crops only:
maize, soybean, sunflower, buckwheat and pea. Winter wheat, winter rapeseed
and winter rye were present in the farm history but silently fell back to a
farm-wide weather graph.

The weather-detail generator now takes both crop groups from
`культури_погода.json`:

- spring crops: maize, soybean, sunflower, buckwheat, pea;
- winter crops: winter wheat, winter rapeseed, winter rye.

Verification after regeneration: eight crop rows are returned by the local
report API. The field 1404 card now resolves winter rapeseed directly instead
of showing the fallback context.

## Profile depth distribution

`картка.json` has one 16-signal passport per product field.

| Known signals in the passport | Fields | Interpretation |
| ---: | ---: | --- |
| 12 | 22 | Deep card: soil plus partial operational history. |
| 3 | 22 | Historical card with a small number of contextual signals. |
| 2 | 62 | Historical card; no detailed causal reading. |
| 1 | 26 | Minimal historical card. |
| 0 | 1 | Data-card only. |

The visible label must always distinguish `measured`, `modelled`, and
`unknown`. In particular, 22 deep cards contain 8 measured signals; the other
known signals are not to be relabelled as laboratory measurements.

## Next implementation slice

Expose this existing 16-signal passport in the selected-field card as a
compact, expandable `Межа висновку` view:

1. group signals by result, weather, technology and soil;
2. show `measured / modelled / unknown` per signal;
3. let every active factor tab cite only its own available signals;
4. keep the existing four-tab composition and do not start zonation or
   planning.
