import struct, hashlib, os, sys

SRC = '/workspace/quantum/areeb_extract/dqi.kmb'
TAG = (b'reroll:' + sys.argv[1].encode()) if len(sys.argv) > 1 else b'reroll:vibe1'
DST = f'/tmp/dqi_reroll_{sys.argv[1] if len(sys.argv) > 1 else "vibe1"}.kmb'

h_sha = hashlib.sha256()
with open(SRC, 'rb') as f:
    hdr = f.read(104)
    ver, nq, nb, nreg = struct.unpack_from('<4I', hdr, 16)
    counts = list(struct.unpack_from('<9Q', hdr, 32))
    counts[7] += 1
    counts[8] += len(TAG)

    def pkt():
        return struct.unpack('<QQ', f.read(16))

    pos = 104
    for _ in range(nreg):
        pt, pl = pkt()
        pos += 16
        f.seek(pl, 1)
        pos += pl
    for i in range(10):
        pt, pl = pkt()
        pos += 16
        f.seek(pl, 1)
        pos += pl
    pt, pl = pkt()
    pos += 16
    assert pt == 11, pt
    (ntag,) = struct.unpack_from('<Q', f.read(8))
    ends = []
    for _ in range(ntag):
        ends.append(struct.unpack('<Q', f.read(8))[0])
    chars_before = pl - 8 - 8 * ntag

    out = open(DST, 'wb')
    out.write(hdr[:32] + struct.pack('<9Q', *counts))
    f.seek(104)
    left = pos - 16 - 104
    while left:
        chunk = f.read(min(1 << 22, left))
        out.write(chunk)
        left -= len(chunk)
    out.write(struct.pack('<QQ', 11, pl + 8 + len(TAG)))
    out.write(struct.pack('<Q', ntag + 1))
    for e in ends:
        out.write(struct.pack('<Q', e))
    out.write(struct.pack('<Q', chars_before + len(TAG)))
    out.write(TAG)
    out.close()

hh = hashlib.sha256()
with open(DST, 'rb') as f:
    for b in iter(lambda: f.read(1 << 24), b''):
        hh.update(b)
print('wrote', DST, os.path.getsize(DST), 'sha256', hh.hexdigest())
