import os, subprocess
env = dict(os.environ); env['KAGGLE_API_TOKEN'] = open('/workspace/s6e12/.kaggle_token').read().strip()
out = subprocess.run(['/workspace/qvenv/bin/kaggle','competitions','submissions','-c','google-verifiable-quantum-circuit-compilation'], env=env, capture_output=True, text=True).stdout
for line in out.splitlines():
    if 'v88' in line or 'fileName' in line or 'date' in line.lower():
        print(line)
    elif line.strip().startswith('60143869') or '60143869' in line:
        print(line)
