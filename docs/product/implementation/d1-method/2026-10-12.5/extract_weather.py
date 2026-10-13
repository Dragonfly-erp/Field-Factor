"""Read-only export of masked phase features from a pinned private weather layer.

Does not fetch data, rebuild Y4, expose station IDs or import product runtime.
Real private-file execution is NOT RUN in this package; see README.
"""
import argparse
import datetime as dt
import hashlib
import json
import math
import pathlib
from compare_controls import reference

DATA_COMMIT = '114d19b8951a2a95d63bfdfe33d64002a035f601'
WEATHER_BLOB = 'b8dd64843645fee1b39a6d8eb181f7ca3ff53b54'
REGISTRY_BLOB = 'a111614bccd3a6bbacd23080b5836b6f98f002e8'
TEMPERATURE = 'temperature_2m_mean (°C)'
RAIN = 'precipitation_sum (mm)'


def git_blob(data):
    return hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()


def pinned_read(path, expected):
    raw = pathlib.Path(path).read_bytes()
    if git_blob(raw) != expected:
        raise ValueError('PINNED_SOURCE_BYTES_MISMATCH; use raw bytes of declared commit')
    return json.loads(raw), hashlib.sha256(raw).hexdigest()


def select_archive(layer, registry, masked_field_number=58):
    if not 1 <= masked_field_number <= len(registry):
        raise ValueError('MASKED_POSITION_OUT_OF_RANGE')
    station = registry[masked_field_number-1].get('метеоточка_id')
    if not station or station not in layer['точки']:
        raise ValueError('DECLARED_FIELD_WEATHER_POINT_MISSING')
    point = layer['точки'][station]
    dates = point['дати']
    temps = point['ряди'][TEMPERATURE]
    rain = point['ряди'][RAIN]
    if not dates or len(dates) != len(temps) or len(dates) != len(rain):
        raise ValueError('WEATHER_COLUMN_LENGTH_MISMATCH')
    parsed = [dt.date.fromisoformat(d) for d in dates]
    if any((b-a).days != 1 for a,b in zip(parsed, parsed[1:])):
        raise ValueError('WEATHER_DATES_NOT_CONTIGUOUS_UNIQUE_ORDERED')
    for values in (temps, rain):
        if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) for v in values):
            raise ValueError('WEATHER_VALUE_MISSING_OR_NONFINITE')
    if any(v < 0 for v in rain):
        raise ValueError('NEGATIVE_PRECIPITATION')
    return {'daily': {'time': dates, 'temperature_2m_mean': temps, 'precipitation_sum': rain}}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--weather-long', required=True)
    parser.add_argument('--field-registry', required=True)
    args = parser.parse_args()
    layer, weather_hash = pinned_read(args.weather_long, WEATHER_BLOB)
    registry, registry_hash = pinned_read(args.field_registry, REGISTRY_BLOB)
    archive = select_archive(layer, registry)
    features = reference().weather_features(archive)
    # The .4 function carried proxy metadata; replace every proxy provenance field.
    features.update({
        'version': '2026-10-12.5',
        'origin': 'FIELD_ASSIGNED_REANALYSIS_GRID_NOT_FIELD_OBSERVATION',
        'source_commit': DATA_COMMIT,
        'source_repo': 'Field-Factor-Data',
        'source_path': 'проміжне/weather_daily_long.json',
        'masked_field_number': 58,
        'selection': 'EXACT_REGISTRY_WEATHER_POINT; NO_SPATIAL_AVERAGE',
        'source_git_blobs': {'weather': WEATHER_BLOB, 'registry': REGISTRY_BLOB},
        'source_sha256': {'weather': weather_hash, 'registry': registry_hash},
        'execution': 'DERIVED_FEATURE_EXPORT_COMPLETED',
        'real_product_runtime_run': False,
        'accepted_Y4_read': False,
    })
    features.pop('proxy_separation_km', None)
    print(json.dumps(features, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
