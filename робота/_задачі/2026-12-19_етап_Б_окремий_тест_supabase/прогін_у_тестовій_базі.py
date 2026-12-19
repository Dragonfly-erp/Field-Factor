import sys, json, time
sys.path.insert(0, r"C:\WORK D\FieldFactor")
from app.core.мозок import шлюз_і_черга as G

SBX = sys.argv[1]
SEASON = 2026
gw = G.ШлюзМозкуHTTP(url="https://odgntzvjcztfsobrfyjx.supabase.co/functions/v1/brain-worker", шлях_ключа=r"C:\WORK D\Паролі\FieldFactor_test_device.key")
w = G.ОбробникЧергиМозку(gw, default_season=SEASON)
w.оновити_знання_зі_шлюзу(оновити_довідники=True, оновити_правила=True)
bs = [b for b in w._прив_язки() if b["organization_id"] == SBX]
print("полів:", len(bs), flush=True)
cache = {}
n_ok = 0
errs = []
t0 = time.time()
for b in bs:
    t1 = time.time()
    try:
        mem = w._побудувати_пам_ять(SBX, b["field_id"], SEASON, примусово_експорт=True)
        for prof in G.ПРОФІЛІ_ПОВНОГО_СЕЗОНУ:
            w._записати_профіль(mem, prof, job_id=None, job_cache=cache)
            n_ok += 1
        print("OK", b["field_id"][:8], round(time.time() - t1, 1), "с", flush=True)
    except Exception as e:
        errs.append((b["field_id"], f"{type(e).__name__}: {e}"))
        print("ERR", b["field_id"][:8], type(e).__name__, str(e)[:300], flush=True)
print(json.dumps({"прогонів": n_ok, "помилок": len(errs), "сек": round(time.time() - t0, 1)}, ensure_ascii=False))
