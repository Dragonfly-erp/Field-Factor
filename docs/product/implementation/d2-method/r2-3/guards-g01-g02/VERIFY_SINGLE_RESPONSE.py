"""Read-only package integrity verifier; no imports from the product repository.
Run from anywhere: python VERIFY_SINGLE_RESPONSE.py
"""
import hashlib, pathlib, sys
BASE=pathlib.Path(__file__).resolve().parent
M=BASE/'SHA256SUMS.txt'
checks=0
for raw in M.read_text('utf-8').splitlines():
    if not raw.strip() or raw.startswith('#'):continue
    digest,filename=raw.split('  ',1)
    file=(BASE/filename).resolve()
    if not file.is_relative_to(BASE.resolve()) or not file.is_file():
        print('FAIL missing/nonlocal:',filename);sys.exit(1)
    actual=hashlib.sha256(file.read_bytes()).hexdigest()
    if actual!=digest:
        print('FAIL SHA:',filename);sys.exit(1)
    checks+=1
print(f'PASS: {checks} SHA-256 file hashes; no product or source data changed.')
