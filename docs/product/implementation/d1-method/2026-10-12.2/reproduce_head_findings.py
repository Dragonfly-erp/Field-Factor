"""Read-only reproduction: pass exact-HEAD copy of контрасти.py as argv[1]."""
import importlib.util
import json
import sys

spec=importlib.util.spec_from_file_location("head_contrasts",sys.argv[1])
head=importlib.util.module_from_spec(spec)
spec.loader.exec_module(head)


def params(slope):
    return {"centre_rate":0,"rate_scale":1,"intercept":10,
            "linear_coefficient":slope,"quadratic_coefficient":0}


model={"model_id":"SYNTHETIC_TEST_ONLY","shape":"QUADRATIC_IN_SCALED_RATE",
       "support":{"low":0,"high":2},"parameter_set":params(.2)}
pairs=[{"mechanism":"W","E":"e0","E_prime":"e1"},
       {"mechanism":"W","E":"e0","E_prime":"e2"}]
med=head.чутливість(model,1,0,pairs,{"e0":params(0),"e1":params(.1),"e2":params(.5)})
missing=head.чутливість(model,1,0,[{"mechanism":"W","E":"absent1","E_prime":"absent2"}],{})
weights=head.зважити_сценарії([{"scenario_id":"a","delta_y_t_ha":1},
                            {"scenario_id":"b","delta_y_t_ha":None}],{"a":.5,"b":.5},"test")
report={"head":"7975d77c7e186ba4d863fc1854c608c630d714b5",
        "median":{"overall":med["median_abs_D_k"],"mechanism":med["by_mechanism"][0]["median_abs_D_k"],"expected":.3},
        "missing_context":{"actual_D":missing["rows"][0]["D_k"],"expected":None},
        "partial_future_weights":{"actual":weights["weighted_delta_y_t_ha"],"expected":None},
        "scope":"isolated exact-head helper; not an API/UI replay"}
assert abs(report["median"]["mechanism"]-.5)<1e-9
assert abs(report["median"]["overall"]-.3)<1e-9
assert report["missing_context"]["actual_D"]==0
assert report["partial_future_weights"]["actual"]==.5
print(json.dumps(report,ensure_ascii=False,indent=2))
