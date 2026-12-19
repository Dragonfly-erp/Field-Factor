# -*- coding: utf-8 -*-
"""Хвиля 8-B (W8-B): Реальний дощ_мірила, 1 автоповтор валідатора ШІ, запис резюме_господарства_ші у brain_run, токени в аудиті."""
from __future__ import annotations

import unittest
from unittest import mock

from app.core.лічильник_ядра import збірка as ЗБ
from app.core.мозок import інтелект_ші as ШІ
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import шлюз_і_черга as ШЛ
from scripts import audit_test_invariants as AUDIT


def _make_field_review_packet() -> ШІ.ЗрізФактівЯдра:
    mask = ШІ.МаскаКонтекстуШІ()
    return ШІ.ЗрізФактівЯдра(
        task="field_review",
        field_key="fld-retry-test",
        facts_payload={"поле": {"назва": "Поле-А"}, "факти": []},
        allowed_ids={"fact_1", "why_1"},
        allowed_numbers={5.13, 4.24},
        derived_numbers=set(),
        signed_numbers=set(),
        mask=mask,
    )


def _review_payload(extra_text: str, refs: list[str] | None = None) -> dict:
    return {
        "оцінка_ШІ_не_перевірено": True,
        "індивідуальність_поля": "Поле-А має виражений потенціал.",
        "головний_висновок": f"Короткий висновок. {extra_text}".strip(),
        "ланцюги_причин": [
            {
                "назва": "Головний фактор",
                "пояснення": "Фактор підтверджено.",
                "refs": refs if refs is not None else ["fact_1"],
            }
        ],
        "гіпотези_нез_ясованого": [],
        "що_робити_наступного_сезону": [
            {
                "пріоритет": 1,
                "дія": "Уточнити аналізи ґрунту перед сезоном.",
                "очікуваний_сенс": "Зменшити невизначеність.",
                "refs": ["why_1"],
            }
        ],
    }


class _SeqClient:
    def __init__(self, responses: list[dict]) -> None:
        self._responses = list(responses)
        self.calls: list[dict] = []

    def викликати(self, **kwargs) -> dict:
        self.calls.append(dict(kwargs))
        return self._responses.pop(0)


class TestWave8B(unittest.TestCase):
    def test_zbіrka_returns_rain_norm_key(self) -> None:
        daily = {
            f"{y}-{m:02d}-{d:02d}": {"t_max": 22.0, "t_min": 11.0, "p": 2.0}
            for y in range(2020, 2026)
            for m in (4, 5, 6, 7, 8)
            for d in (1, 10, 20)
        }
        res = ЗБ.зібрати_розбір(
            "fld_rain",
            "Кукурудза на зерно",
            2025,
            6.5,
            daily,
            зони=[{"id": "z1", "площа": 10.0, "pH": 5.5, "pH_водний": 5.5}],
            дозволити_коротку_базу=True,
        )
        self.assertIn("дощ_мірила", res)
        self.assertIsInstance(res["дощ_мірила"], dict)
        self.assertIn("дощ_норми_мм", res["дощ_мірила"])

    def test_ai_retry_recovers_on_second_attempt_without_loosening_validator(self) -> None:
        pkt = _make_field_review_packet()
        bad_json = _review_payload("Перевірити шар 60 см перед оранкою.")
        good_json = _review_payload("Перевірити глибокий шар ґрунту перед оранкою.")
        client = _SeqClient([
            {
                "status": "completed",
                "model": "claude-opus-5-5",
                "parsed_json": bad_json,
                "usage": {"input_tokens": 1000, "output_tokens": 200},
                "latency_sec": 1.1,
            },
            {
                "status": "completed",
                "model": "claude-opus-5-5",
                "parsed_json": good_json,
                "usage": {"input_tokens": 1100, "output_tokens": 210},
                "latency_sec": 1.2,
            },
        ])
        eng = ШІ.ІнтелектШІ(
            client=client,
            max_usd_per_field=None,
            max_usd_per_run=None,
            max_usd_per_day=None,
            max_validation_retries=1,
        )
        out = eng._виконати_запит(pkt, use_opus=True)
        self.assertFalse(out["fallback_used"])
        self.assertTrue(out["validation"]["passed"])
        self.assertEqual(len(client.calls), 2)
        self.assertIn("ВИПРАВЛЕННЯ_ВАЛІДАТОРА", client.calls[1]["user_content"])
        self.assertIn("60", client.calls[1]["user_content"])
        self.assertIn("см", client.calls[1]["user_content"])
        self.assertEqual(out["ai_meta"]["validation_retries"], 1)
        self.assertTrue(out["ai_meta"]["first_attempt_violations"])
        self.assertGreater(out["ai_meta"]["cost_usd"], 0.0)
        self.assertEqual(len(eng.tracker.calls), 2)
        self.assertEqual(eng.tracker.calls[0]["status"], "validation_retry")
        self.assertEqual(eng.tracker.calls[1]["status"], "ok")

    def test_ai_retry_falls_back_when_second_attempt_also_fails(self) -> None:
        pkt = _make_field_review_packet()
        bad_json = _review_payload("Вигадане число 777 кг/га.")
        client = _SeqClient([
            {
                "status": "completed",
                "model": "claude-opus-5-5",
                "parsed_json": bad_json,
                "usage": {"input_tokens": 1000, "output_tokens": 200},
                "latency_sec": 1.0,
            },
            {
                "status": "completed",
                "model": "claude-opus-5-5",
                "parsed_json": bad_json,
                "usage": {"input_tokens": 1000, "output_tokens": 200},
                "latency_sec": 1.0,
            },
        ])
        eng = ШІ.ІнтелектШІ(
            client=client,
            max_usd_per_field=None,
            max_usd_per_run=None,
            max_usd_per_day=None,
            max_validation_retries=1,
        )
        out = eng._виконати_запит(pkt, use_opus=True)
        self.assertTrue(out["fallback_used"])
        self.assertEqual(len(client.calls), 2)
        self.assertEqual(len(eng.tracker.calls), 2)

    def test_system_contract_forbids_invented_depths_and_empty_refs(self) -> None:
        self.assertIn("60 см", ШІ.СИСТЕМНИЙ_КОНТРАКТ_ШІ)
        self.assertIn("refs: []", ШІ.СИСТЕМНИЙ_КОНТРАКТ_ШІ)

    def test_write_farm_summary_into_budget_brain_run(self) -> None:
        gw = mock.MagicMock()
        gw.викликати.return_value = {"ok": True, "id": 99}
        worker = ШЛ.ОбробникЧергиМозку(gw, ai_enabled=True, ai_dry_run=True)
        worker._небо = mock.MagicMock(snapshot_sha256="abc123")
        mem = ПМ.FieldMemoryView(
            organization_id="org-w8b",
            farm_name="ТестГосп",
            field_id="fld-anchor",
            field_name="Якірне поле",
            area_ha=100.0,
            season=2026,
            as_of_date="2026-12-19",
            memory_revision=3,
            atoms={},
            crop_history={},
            yield_history={},
            peer_yields_by_year={},
            peer_records_by_year={},
            soil_zones=[],
            soil_raw_for_core=None,
            daily_weather_for_core={},
            weather_summary={},
            satellite_for_core=None,
            farm_prices={},
        )
        bud_calc = {"page": {"варіанти": []}, "why": {}}
        farm_sum = {
            "оцінка_ШІ_не_перевірено": True,
            "джерело": "anthropic_ai",
            "fallback_used": False,
            "головні_висновки": [{"текст": "Ключовий висновок", "refs": ["fact_1"]}],
            "ai_meta": {"model": "claude-opus-5-5", "cost_usd": 0.05},
            "validation": {"passed": True},
        }
        res = worker.записати_резюме_господарства_у_бюджет(mem, bud_calc, farm_sum, job_id=42)
        self.assertTrue(res["ai_farm_summary_saved"])
        gw.викликати.assert_called_once()
        action, payload = gw.викликати.call_args[0]
        self.assertEqual(action, "write_run")
        self.assertEqual(payload["profile"], "бюджет_варіанти")
        self.assertEqual(payload["job_id"], 42)
        self.assertIn("резюме_господарства_ші", payload["page"])
        self.assertEqual(payload["page"]["резюме_господарства_ші"]["ai_meta"]["model"], "claude-opus-5-5")

    def test_audit_extract_ai_entry_reads_tokens_key(self) -> None:
        entry = AUDIT._extract_ai_entry(
            {
                "оцінка_ШІ_не_перевірено": True,
                "fallback_used": False,
                "ai_meta": {
                    "model": "claude-opus-5-5",
                    "cost_usd": 0.108,
                    "tokens": {
                        "input_tokens": 4200,
                        "cache_read_input_tokens": 1800,
                        "cache_creation_input_tokens": 300,
                        "output_tokens": 950,
                    },
                },
                "validation": {"passed": True, "unverified_numbers": []},
            },
            field_id="f1",
            field_name="Карпівці",
            season=2026,
            profile="розбір_сезону",
            block_key="висновок_ші",
        )
        self.assertEqual(entry["input_tokens"], 4200)
        self.assertEqual(entry["cache_read_tokens"], 1800)
        self.assertEqual(entry["cache_write_tokens"], 300)
        self.assertEqual(entry["output_tokens"], 950)
        self.assertAlmostEqual(entry["cost_usd"], 0.108, places=5)
        self.assertTrue(entry["validator_passed"])


if __name__ == "__main__":
    unittest.main()
