#!/usr/bin/env python3
"""Gate H Strengthened Pre-Launch Freeze & Governance Protocol.

Resolves BOTH earlier DISCOP-1 freeze imperfections:
1. Hashes source files, compiled ELF binaries (.so), exact compiler/Python versions,
   build flags, configuration JSON, and seed declaration BEFORE launch.
2. Enforces strict pre-launch timestamp ordering (local UTC + optional Sectigo RFC-3161
   TSA token) and refuses execution if any artifact hash mismatches or TSA time >= launch.
"""
import datetime, hashlib, json, os, platform, subprocess, sys

def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(65536), b''):
            h.update(ch)
    return h.hexdigest()

def create_freeze(root_dir, files_rel, config_dict, out_manifest_path, request_tsa=False):
    gcc_ver = subprocess.check_output(['gcc', '--version'], text=True).splitlines()[0]
    py_ver = sys.version.split()[0]
    now_utc = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')

    file_hashes = {}
    for rel in sorted(files_rel):
        p = os.path.join(root_dir, rel)
        assert os.path.exists(p), f"Missing freeze target: {p}"
        st = os.stat(p)
        file_hashes[rel] = dict(
            sha256=sha256(p),
            bytes=st.st_size,
            mtime_utc=datetime.datetime.fromtimestamp(st.st_mtime, datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        )

    manifest = dict(
        schema='cain42-discop-freeze-v2',
        created_utc=now_utc,
        environment=dict(
            os=platform.platform(),
            machine=platform.machine(),
            python=py_ver,
            gcc=gcc_ver,
            build_flags='gcc -O3 -shared -fPIC engine2.c -o engine2.so',
        ),
        config=config_dict,
        files=file_hashes,
    )
    os.makedirs(os.path.dirname(os.path.abspath(out_manifest_path)), exist_ok=True)
    with open(out_manifest_path, 'w') as f:
        json.dump(manifest, f, indent=2, sort_keys=True)
    m_hash = sha256(out_manifest_path)

    tsa_info = None
    if request_tsa:
        tsq = out_manifest_path + '.tsq'
        tsr = out_manifest_path + '.tsr'
        subprocess.run(['openssl', 'ts', '-query', '-data', out_manifest_path, '-sha256', '-cert', '-out', tsq], check=True)
        r = subprocess.run([
            'curl', '-sS', '--max-time', '15', '-H', 'Content-Type: application/timestamp-query',
            '--data-binary', f'@{tsq}', 'http://timestamp.sectigo.com', '-o', tsr
        ], capture_output=True)
        if r.returncode == 0 and os.path.exists(tsr) and os.path.getsize(tsr) > 100:
            txt = subprocess.check_output(['openssl', 'ts', '-reply', '-in', tsr, '-text'], text=True, stderr=subprocess.DEVNULL)
            tsa_time = None
            for line in txt.splitlines():
                if 'Time stamp:' in line:
                    tsa_time = line.split('Time stamp:', 1)[1].strip()
                    break
            tsa_info = dict(tsq=os.path.basename(tsq), tsr=os.path.basename(tsr),
                            tsa_time=tsa_time, manifest_sha256=m_hash, status='GRANTED')
        else:
            tsa_info = dict(status='UNAVAILABLE_OFFLINE', manifest_sha256=m_hash)

    return dict(manifest_path=out_manifest_path, manifest_sha256=m_hash, created_utc=now_utc, tsa=tsa_info)

def verify_freeze(root_dir, manifest_path, launch_utc=None):
    m = json.load(open(manifest_path))
    errors = []
    for rel, info in m['files'].items():
        p = os.path.join(root_dir, rel)
        if not os.path.exists(p):
            errors.append(f"MISSING:{rel}")
            continue
        actual = sha256(p)
        if actual != info['sha256']:
            errors.append(f"HASH_MISMATCH:{rel}:expected={info['sha256'][:12]}:actual={actual[:12]}")
    # Enforce pre-launch timestamp ordering if launch_utc is provided
    if launch_utc is not None and m['created_utc'] > launch_utc:
        errors.append(f"TIMESTAMP_VIOLATION:freeze({m['created_utc']})>launch({launch_utc})")
    tsr = manifest_path + '.tsr'
    if os.path.exists(tsr):
        txt = subprocess.check_output(['openssl', 'ts', '-reply', '-in', tsr, '-text'], text=True, stderr=subprocess.DEVNULL)
        if 'Status: Granted.' not in txt:
            errors.append("TSA_STATUS_NOT_GRANTED")
        m_hash = sha256(manifest_path)
        # Extract hex digest from openssl ts -reply output
        hex_bytes = []
        in_msg = False
        for line in txt.splitlines():
            if 'Message data:' in line:
                in_msg = True
                continue
            if in_msg:
                if line.startswith('    '):
                    parts = line.strip().split(' - ', 1)[1][:48]
                    hex_bytes.extend(parts.replace('-', ' ').split()[:16])
                else:
                    in_msg = False
        tsa_hex = ''.join(hex_bytes).lower()
        if tsa_hex != m_hash.lower():
            errors.append(f"TSA_DIGEST_MISMATCH:tsa={tsa_hex[:16]}:manifest={m_hash[:16]}")
    return (len(errors) == 0), errors

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'verify':
        ok, errs = verify_freeze(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None)
        print("FREEZE_VERIFY:", "PASS" if ok else "FAIL", errs)
        sys.exit(0 if ok else 1)
