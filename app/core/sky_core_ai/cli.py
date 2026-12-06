"""Local SKY CORE AI pilot entry point; no implicit paid request."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.sky_core_ai.pilot import run_mock, run_openai_synthetic  # noqa: E402


def _output_path(raw: str) -> Path:
    out = Path(raw).resolve()
    if out == ROOT or ROOT in out.parents:
        raise ValueError("pilot artifacts must be outside the Git candidate")
    original = Path(r"C:\WORK D\FieldFactor").resolve()
    if out == original or original in out.parents:
        raise ValueError("the original project is read-only")
    if out.exists():
        raise FileExistsError("choose a new output directory for an immutable pilot run")
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="FieldFactor SKY CORE AI local pilot")
    sub = parser.add_subparsers(dest="command", required=True)
    mock = sub.add_parser("mock", help="free synthetic tool/coverage run")
    mock.add_argument("--out", required=True)
    paid = sub.add_parser("api-smoke", help="explicitly paid synthetic Responses API smoke")
    paid.add_argument("--out", required=True)
    paid.add_argument("--model", choices=("gpt-6.2-astra", "gpt-6.2-sol"), default="gpt-6.2-astra")
    paid.add_argument("--cap-usd", required=True, type=float)
    paid.add_argument("--confirm-paid", choices=("PAY",), required=True)
    paid.add_argument("--sdk-dir", required=True, help="isolated local directory containing the pinned OpenAI SDK")
    args = parser.parse_args(argv)
    out = _output_path(args.out)
    if args.command == "mock":
        result = run_mock()
    else:
        sdk_dir = Path(args.sdk_dir).resolve()
        if not (sdk_dir / "openai" / "__init__.py").is_file() or sdk_dir == ROOT or ROOT in sdk_dir.parents:
            raise ValueError("SDK must be in an isolated directory outside the candidate")
        sys.path.insert(0, str(sdk_dir))
        local = os.environ.get("LOCALAPPDATA")
        if not local:
            raise RuntimeError("LOCALAPPDATA is required for the persistent pilot budget ledger")
        result = run_openai_synthetic(model=args.model, cap_usd=args.cap_usd,
                                     ledger_path=Path(local) / "FieldFactor" / "SKY_CORE_AI" / "budget-ledger.json")
    out.mkdir(parents=True, exist_ok=False)
    result_path = out / "result.json"
    result_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", "utf-8")
    module_files = ("questions.py", "toolbox.py", "pilot.py", "cli.py", "secrets.py")
    hashes = {name: hashlib.sha256((Path(__file__).parent / name).read_bytes()).hexdigest()
              for name in module_files}
    manifest = {"mode": args.command, "case": "synthetic_sowing_01", "result_sha256":
                hashlib.sha256(result_path.read_bytes()).hexdigest(), "code_sha256": hashes,
                "api_status": result.get("api_status", "NOT_RUN"), "canonical_writes": 0,
                "activated": False, "full_client_data_sent": False}
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", "utf-8")
    print(f"{args.command}: {result['status']}; API {manifest['api_status']}; output {out}")
    return 0 if result["status"] == "EXPERIMENTAL_DRAFT" else 2


if __name__ == "__main__":
    raise SystemExit(main())
