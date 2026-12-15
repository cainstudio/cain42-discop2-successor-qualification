#!/usr/bin/env python3
"""Gate H Deliberate Tamper Detection Suite (6 adversarial mutations).

Copies a sealed package into an isolated temporary directory, applies 6 distinct
1-byte / metadata tamper mutations, and verifies that the governance & offline
verifier rejects 6/6 mutations while passing the untampered package.
"""
import json, os, shutil, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from freeze_protocol import verify_freeze

def run_tamper_suite(pkg_root, manifest_rel, verifier_rel=None):
    results = []
    # Baseline untampered check
    ok0, errs0 = verify_freeze(pkg_root, os.path.join(pkg_root, manifest_rel), launch_utc='2099-01-01T00:00:00Z')
    results.append(dict(test='0_untampered_baseline', expected='PASS', got=('PASS' if ok0 else 'FAIL'),
                        passed=ok0, detail=errs0))

    mutations = [
        ('1_flip_1byte_engine2_c', 'src/engine2.c', 'byte'),
        ('2_flip_1byte_engine2_so', 'src/engine2.so', 'byte'),
        ('3_flip_1byte_successor_py', 'src/successor.py', 'byte'),
        ('4_modify_seed_config_in_manifest', manifest_rel, 'config_tamper'),
        ('5_post_launch_freeze_timestamp', manifest_rel, 'timestamp_violation'),
        ('6_delete_compiled_binary', 'src/engine2.so', 'delete'),
    ]

    for name, target_rel, kind in mutations:
        with tempfile.TemporaryDirectory() as td:
            copy_root = os.path.join(td, 'pkg')
            shutil.copytree(pkg_root, copy_root, ignore=shutil.ignore_patterns('.git', '__pycache__', 'runs'))
            target = os.path.join(copy_root, target_rel)
            mpath = os.path.join(copy_root, manifest_rel)
            launch_utc = '2099-01-01T00:00:00Z'

            if kind == 'byte':
                b = bytearray(open(target, 'rb').read())
                b[len(b) // 2] ^= 0x01
                open(target, 'wb').write(b)
            elif kind == 'delete':
                os.remove(target)
            elif kind == 'config_tamper':
                # Modify config inside manifest while leaving .tsr pointing to original manifest!
                m = json.load(open(mpath))
                m['config']['tampered'] = True
                json.dump(m, open(mpath, 'w'), indent=2, sort_keys=True)
            elif kind == 'timestamp_violation':
                # Simulate launch timestamp BEFORE freeze timestamp
                launch_utc = '2020-01-01T00:00:00Z'

            ok, errs = verify_freeze(copy_root, mpath, launch_utc=launch_utc)
            detected = (not ok)
            results.append(dict(test=name, expected='REJECT', got=('REJECT' if detected else 'ACCEPT_BUG'),
                                passed=detected, detail=errs))

    all_pass = all(r['passed'] for r in results)
    return dict(all_passed=all_pass, total=len(results), passed_count=sum(r['passed'] for r in results), tests=results)

if __name__ == '__main__':
    res = run_tamper_suite(sys.argv[1], sys.argv[2])
    print(json.dumps(res, indent=2))
    sys.exit(0 if res['all_passed'] else 1)
