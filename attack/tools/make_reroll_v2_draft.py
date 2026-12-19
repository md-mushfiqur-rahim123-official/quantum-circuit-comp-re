"""Re-roll a .kmb by appending an INFO_TAG 'reroll:<label>' op (ThemBones scheme).

kmb v2: header = magic(16) + <4I (version,nq,nb,nreg) + <9Q counts (ops,qqq,qq,q,b,c,angle,
info_tags,info_tag_chars) = 104 bytes. Then packets '<QQ type,len' + payload:
nreg x type-0 register packets, then type 1 (ops, 1 byte/op), types 2..9 (u32 streams),
type 10 (angles), type 11 (info tags: '<Q ntag' + ntag u64 end offsets + chars).

Changes:
- counts: ops+1, info_tags+1, info_tag_chars+len(TAG)
- packet 1: len+1, payload + one 0x06 (INFO_TAG op, no operands)
- packet 11: len+8+len(TAG); payload: '<Q ntag+1' + old ends + old chars + new end + TAG

Usage: python3 make_reroll.py <label> [src.kmb] -> /tmp/dqi_reroll_<label>.kmb + sha256
"""
import struct, hashlib, os, sys

label = sys.argv[1] if len(sys.argv) > 1 else 'vibe1'
TAG = b'reroll:' + label.encode()
SRC = sys.argv[2] if len(sys.argv) > 2 else '/workspace/quantum/areeb_extract/dqi.kmb'
DST = f'/tmp/dqi_reroll_{label}.kmb'

with open(SRC, 'rb') as f:
    hdr = f.read(104)
    ver, nq, nb, nreg = struct.unpack_from('<4I', hdr, 16)
    counts = list(struct.unpack_from('<9Q', hdr, 32))
    info = []  # (type, plen, ntag_for_pkt11)
    pos = 104
    for _ in range(nreg):
        pt, pl = struct.unpack('<QQ', f.read(16))
        info.append((pt, pl, None))
        f.seek(pl, 1)
        pos += 16 + pl
    for j in range(11):
        pt, pl = struct.unpack('<QQ', f.read(16))
        ntag = None
        if pt == 11:
            (ntag,) = struct.unpack('<Q', f.read(8))
            f.seek(pl - 8, 1)
        else:
            f.seek(pl, 1)
        info.append((pt, pl, ntag))
        pos += 16 + pl
ops_i = nreg
pkt11_i = nreg + 10
assert info[ops_i][0] == 1 and info[pkt11_i][0] == 11
ntag = info[pkt11_i][2]
pl11 = info[pkt11_i][1]
chars_len = pl11 - 8 - 8 * ntag

counts[0] += 1
counts[7] += 1
counts[8] += len(TAG)

with open(SRC, 'rb') as f, open(DST, 'wb') as out:
    out.write(hdr[:32] + struct.pack('<9Q', *counts))
    f.seek(104)
    for i, (pt, pl, _) in enumerate(info):
        if i == ops_i:
            out.write(struct.pack('<QQ', pt, pl + 1))
        elif i == pkt11_i:
            out.write(struct.pack('<QQ', pt, pl + 8 + len(TAG)))
        else:
            out.write(struct.pack('<QQ', pt, pl))
        left = pl
        if i == pkt11_i:
            left = chars_len
        while left:
            chunk = f.read(min(1 << 22, left))
            if not chunk:
                break
            out.write(chunk)
            left -= len(chunk)
        if i == ops_i:
            out.write(b'\x06')
        if i == pkt11_i:
            out.write(struct.pack('<Q', ntag + 1))
            out.write(struct.pack('<Q', chars_len + len(TAG)))
            out.write(TAG)

h = hashlib.sha256()
with open(DST, 'rb') as f:
    for b in iter(lambda: f.read(1 << 24), b''):
        h.update(b)
print('wrote', DST, os.path.getsize(DST), 'sha256', h.hexdigest())
