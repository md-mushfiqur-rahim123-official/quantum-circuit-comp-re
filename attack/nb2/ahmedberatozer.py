import hashlib, json, math, os, pathlib, sys
os.environ.update(OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1')
import pandas as pd
from IPython.display import display

INPUT = pathlib.Path(os.environ.get('QCT_INPUT', '/kaggle/input'))
WORK = pathlib.Path(os.environ.get('QCT_WORK', '/kaggle/working'))
SUB = pathlib.Path(os.environ.get('QCT_SUB', '/tmp/v23_submission'))
SLUG = 'google-verifiable-quantum-circuit-compilation'
COMP = next(p for p in [INPUT / 'competitions' / SLUG, INPUT / SLUG] if (p / 'kickmix').exists())
DATA = next(INPUT.rglob('vqcc_v7.py')).parent
ROOTS = [p for p in INPUT.iterdir() if p.name not in (SLUG, 'competitions')]   # everything but the competition data
import lzma, shutil
XZ = pathlib.Path(os.environ.get('QCT_XZ', '/tmp/v23_xz'))
for i, p in enumerate(sorted(q for r in ROOTS for q in r.rglob('*.kmb.xz') if q.is_file())):   # xz-packed circuits: unpack once
    dst = XZ / str(i) / p.name[:-3]
    dst.parent.mkdir(parents=True, exist_ok=True)
    with lzma.open(p) as f, open(dst, 'wb') as g:
        shutil.copyfileobj(f, g, 1 << 22)
    print('unpacked', p.name, '->', dst, dst.stat().st_size // 2**20, 'MiB')
if XZ.exists():
    ROOTS.append(XZ)
WORK.mkdir(parents=True, exist_ok=True)
SUB.mkdir(parents=True, exist_ok=True)
WORKERS = int(os.environ.get('QCT_WORKERS', os.cpu_count() or 4))
REFERENCE = {'invsqrt': 2076774.233715282, 'dqi': 24439474177519.598, 'dfthcsos': 3355599588.3155365}
print('competition data:', COMP, '| v7 folder:', DATA, '| other inputs:', [p.name for p in ROOTS], '| workers:', WORKERS)


#===== CELL =====
sys.path.insert(0, str(DATA))
import vqcc_v7 as V
V.PINS = {   # output file -> SHA-256; the notebook pins every file itself
    'dfthcsos/angle_k_0.kmb': 'd3aab7479fe3b8510e3af3797a14ec8d9bfa226d7aa7717ae4e93f496d2d9538',
    'dfthcsos/angle_k_1.kmb': '4595e5dcc982295db2520c8497219e1768757edf3aa9e706fa44b1716f996ed2',
    'dfthcsos/angle_k_10.kmb': 'f28f2ead2b7eb3d45aadf4e0bb9f9399c7d8f016247d7020ae39dbd9c062cace',
    'dfthcsos/angle_k_11.kmb': '7b9094ddc215c6c7db223fe319e6d2a6f67c1669f412e4d3281c280723df5b81',
    'dfthcsos/angle_k_12.kmb': 'd49dfbfdb8cff3c3d680e4ef65a3d1a01db7a2fc666f49a522d7f58f50305e78',
    'dfthcsos/angle_k_13.kmb': 'cb7e48a7029323a6ec11c0f6dede5f5e0443f67da92e0e6554ff9120b8279efd',
    'dfthcsos/angle_k_14.kmb': '07fcdcb75d3a9e7f2573e057376ec20b7a56bf9a53fe7d7f00fb351614c2003f',
    'dfthcsos/angle_k_2.kmb': '77dec28c5ebffe723fb58717a31c017d66c44cbec220bc3cc5a15a2fff051aa3',
    'dfthcsos/angle_k_3.kmb': '8e137a014a1325450eaf9ec15bc824475b757b3a05bbc542eed9cccfd6b5ec53',
    'dfthcsos/angle_k_4.kmb': 'd9f2a0d739142a1d20789352c617cccc702a8f0b4b17f91971e4e4ef3e6f6c3f',
    'dfthcsos/angle_k_5.kmb': 'bd0886bb6c3d5c04f5e1fd29dbd2562d1c7e5b1a7406bc1abde6819093a0880e',
    'dfthcsos/angle_k_6.kmb': '12c0c6f92d708ff7d852f2c6f36a40ecf4369249fa1f0ab4527b08e0152e7558',
    'dfthcsos/angle_k_7.kmb': '93dc9742392a0dd6e754aebbbea1519014292a56b6908dfce5ae417f2cde73d6',
    'dfthcsos/angle_k_8.kmb': 'd43bd96b88e6ef38c7ea9e697856646af4259889b75d1bc67a94a1768670b5a6',
    'dfthcsos/angle_k_9.kmb': 'a5960a572c39a3996b3919eb8bc18066b8aa78d3fc83bc7435d7e5550de3a2a6',
    'dfthcsos/submission.npz': 'afe042b5ab87e7c219a90bd7965bd256488337f05bd08ee69cf864b34be93261',
    'dqi.kmb': '77bace9de69cc6023fb58eda1c58dc70cb0966e5d420c09c2afb12e2fb536b92',
    'invsqrt.kmb': '87cb9aa974f6acf15ee2067161937132428ac84e8955e5c128306751774a3d83',
}
ORIGIN = V.build(SUB, ROOTS)
for out, src in ORIGIN.items():
    print(f'{out:28s} <- {src}')
import subprocess, time
VER = COMP / 'verifiers'
ENV = dict(os.environ, PYTHONPATH=os.pathsep.join([str(COMP / 'kickmix'), str(VER)]))
COMMANDS = {   # the official verifiers, unmodified, at their default shot counts
    'invsqrt': [VER / 'invsqrt' / 'verify_submission_invsqrt.py', SUB / 'invsqrt.kmb', '--max-workers', str(WORKERS)],
    'dqi': [VER / 'dqi' / 'verify_submission_dqi.py', SUB / 'dqi.kmb'],
    'dfthcsos': [VER / 'dfthcsos' / 'verify.py', SUB / 'dfthcsos'],
}
RESULTS = {}
for task, cmd in COMMANDS.items():
    t0 = time.time()
    run = subprocess.run([sys.executable, '-u'] + [str(c) for c in cmd] + ['--salt', 'notebook-verification'],
                         capture_output=True, text=True, env=ENV)
    RESULTS[task] = json.loads(run.stdout[run.stdout.index('{'):]) if '{' in run.stdout else {'status': 'NO_OUTPUT', 'stderr': run.stderr[-2000:]}
    print(f"{task}: {RESULTS[task].get('status')} cost {RESULTS[task].get('score')} ({time.time() - t0:.0f} s)")
assert all(r.get('status') == 'PASS' for r in RESULTS.values()), {k: r.get('status') for k, r in RESULTS.items()}
(WORK / 'verification.json').write_text(json.dumps(RESULTS, indent=1, default=str))
import zipfile
with zipfile.ZipFile(WORK / 'submission.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    for p in sorted(SUB.rglob('*')):
        if p.is_file():
            z.write(p, p.relative_to(SUB).as_posix())
print('submission.zip written,', (WORK / 'submission.zip').stat().st_size // 2**20, 'MiB')


#===== CELL =====
r = RESULTS
rows = [('Inverse square root', 'invsqrt'), ('DQI decoder', 'dqi'), ('FeMoCo lookups', 'dfthcsos')]
table = pd.DataFrame([{'Task': name, 'Qubits': r[k].get('num_qubits'), 'Toffoli (mean)': f"{r[k].get('toffoli_count', 0):,.0f}",
                       'Cost': f"{r[k]['score']:.5g}", 'Reference cost': f'{REFERENCE[k]:.5g}',
                       'Reference / cost': f"{REFERENCE[k] / r[k]['score']:.3f}"} for name, k in rows])
score = math.prod(REFERENCE[k] / r[k]['score'] for k in REFERENCE) ** (1 / 3)
display(table.style.hide(axis='index'))
print(f'Score (geometric mean of reference / cost): {score:.4f}')
