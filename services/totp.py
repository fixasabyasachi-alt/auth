"""
Pure-Python RFC 6238 TOTP Two-Factor Authentication + Zero-Dependency QR SVG Generator.
Compatible with Google Authenticator, Authy, Microsoft Authenticator, Bitwarden,
KeePassXC, 1Password, and Windows WinAuth.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import struct
import time
from urllib.parse import quote


def generate_secret(n_bytes: int = 20) -> str:
    """Return an unpadded Base32 TOTP secret (160-bit default per RFC 4226/6238)."""
    return base64.b32encode(secrets.token_bytes(n_bytes)).decode("ascii").rstrip("=")


def _b32_decode(secret: str) -> bytes:
    clean = "".join(ch for ch in (secret or "").upper() if ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567")
    if not clean:
        return b""
    pad = (-len(clean)) % 8
    return base64.b32decode(clean + ("=" * pad), casefold=True)


def hotp(secret: str, counter: int, digits: int = 6) -> str:
    key = _b32_decode(secret)
    if not key:
        return ""
    msg = struct.pack(">Q", int(counter))
    digest = hmac.new(key, msg, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code_int = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF
    return str(code_int % (10 ** digits)).zfill(digits)


def totp_at(secret: str, for_time: float | None = None, step: int = 30, digits: int = 6) -> str:
    ts = int(time.time() if for_time is None else for_time)
    return hotp(secret, ts // step, digits=digits)


def verify_totp_code(secret: str, code: str, window: int = 1, step: int = 30, digits: int = 6) -> bool:
    """Verify a 6-digit TOTP code allowing +/- `window` 30-second steps."""
    clean_code = "".join(ch for ch in str(code or "") if ch.isdigit())
    if len(clean_code) != digits or not secret:
        return False
    now_step = int(time.time()) // step
    for offset in range(-window, window + 1):
        candidate = hotp(secret, now_step + offset, digits=digits)
        if candidate and hmac.compare_digest(clean_code, candidate):
            return True
    return False


def build_otpauth_uri(secret: str, account_name: str, issuer: str = "ELITE AUTH") -> str:
    label = f"{quote(issuer)}:{quote(account_name)}"
    return (
        f"otpauth://totp/{label}"
        f"?secret={secret}&issuer={quote(issuer)}&algorithm=SHA1&digits=6&period=30"
    )


def generate_backup_codes(count: int = 8) -> list[str]:
    codes = []
    for _ in range(count):
        raw = secrets.token_hex(4).upper()
        codes.append(f"{raw[:4]}-{raw[4:]}")
    return codes


def hash_backup_code(code: str, pepper: str) -> str:
    norm = "".join(ch for ch in str(code or "").upper() if ch.isalnum())
    return hmac.new(pepper.encode("utf-8"), norm.encode("utf-8"), hashlib.sha256).hexdigest()


def hash_backup_codes(codes: list[str], pepper: str) -> str:
    return json.dumps([hash_backup_code(c, pepper) for c in codes])


def consume_backup_code(hashes_json: str, submitted_code: str, pepper: str) -> tuple[bool, str]:
    if not hashes_json or not submitted_code:
        return False, hashes_json or "[]"
    try:
        stored = json.loads(hashes_json)
        if not isinstance(stored, list):
            return False, hashes_json
    except Exception:
        return False, hashes_json
    target = hash_backup_code(submitted_code, pepper)
    for idx, h in enumerate(stored):
        if isinstance(h, str) and hmac.compare_digest(h, target):
            remaining = stored[:idx] + stored[idx + 1 :]
            return True, json.dumps(remaining)
    return False, hashes_json


# ── Compact ISO/IEC 18004 Pure-Python QR Code SVG Encoder (Versions 1..10, ECC-L) ──

_GF_EXP = [0] * 512
_GF_LOG = [0] * 256
_x = 1
for _i in range(255):
    _GF_EXP[_i] = _x
    _GF_LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _GF_EXP[_i] = _GF_EXP[_i - 255]


def _gf_mul(a: int, b: int) -> int:
    return 0 if (a == 0 or b == 0) else _GF_EXP[_GF_LOG[a] + _GF_LOG[b]]


def _rs_gen_poly(deg: int) -> list[int]:
    poly = [1]
    for i in range(deg):
        nxt = [0] * (len(poly) + 1)
        root = _GF_EXP[i]
        for j, c in enumerate(poly):
            nxt[j] ^= c
            nxt[j + 1] ^= _gf_mul(c, root)
        poly = nxt
    return poly


def _rs_encode(data: list[int], ecc_len: int) -> list[int]:
    gen = _rs_gen_poly(ecc_len)
    res = list(data) + [0] * ecc_len
    for i in range(len(data)):
        coef = res[i]
        if coef != 0:
            for j in range(1, len(gen)):
                res[i + j] ^= _gf_mul(gen[j], coef)
    return res[len(data) :]


# (version, total_codewords, ecc_per_block, blocks_g1, data_cw_g1, blocks_g2, data_cw_g2, alignment_centers)
_QR_VER_L = [
    (1,   26,  7, 1,  19, 0,  0, []),
    (2,   44, 10, 1,  34, 0,  0, [6, 18]),
    (3,   70, 15, 1,  55, 0,  0, [6, 22]),
    (4,  100, 20, 1,  80, 0,  0, [6, 26]),
    (5,  134, 26, 1, 108, 0,  0, [6, 30]),
    (6,  172, 18, 2,  68, 0,  0, [6, 34]),
    (7,  196, 20, 2,  78, 0,  0, [6, 22, 38]),
    (8,  242, 24, 2,  97, 0,  0, [6, 24, 42]),
    (9,  292, 30, 2, 116, 0,  0, [6, 26, 46]),
    (10, 346, 18, 2,  68, 2, 69, [6, 28, 50]),
]

_VERSION_INFO_BITS = {
    7: 0x07C94, 8: 0x085BC, 9: 0x09A99, 10: 0x0A4D3,
}


def _make_qr_matrix(text: str) -> list[list[bool]]:
    raw = text.encode("utf-8")
    chosen = None
    for spec in _QR_VER_L:
        ver, tot_cw, ecc_pb, g1_b, g1_d, g2_b, g2_d, _ = spec
        data_cap_bits = (g1_b * g1_d + g2_b * g2_d) * 8
        cc_bits = 8 if ver <= 9 else 16
        if 4 + cc_bits + len(raw) * 8 <= data_cap_bits:
            chosen = spec
            break
    if chosen is None:
        raise ValueError("QR payload too long")

    ver, tot_cw, ecc_pb, g1_b, g1_d, g2_b, g2_d, align_pos = chosen
    data_cw_total = g1_b * g1_d + g2_b * g2_d

    # Encode byte mode bitstream
    bits: list[int] = []
    def _push(val: int, width: int):
        for sh in range(width - 1, -1, -1):
            bits.append((val >> sh) & 1)

    _push(0b0100, 4)  # Byte mode
    _push(len(raw), 8 if ver <= 9 else 16)
    for b in raw:
        _push(b, 8)
    cap_bits = data_cw_total * 8
    _push(0, min(4, cap_bits - len(bits)))
    while len(bits) % 8 != 0:
        bits.append(0)
    pad_bytes = [0xEC, 0x11]
    pi = 0
    while len(bits) < cap_bits:
        _push(pad_bytes[pi & 1], 8)
        pi += 1

    data_bytes = [0] * data_cw_total
    for i in range(data_cw_total):
        v = 0
        for b in range(8):
            v = (v << 1) | bits[i * 8 + b]
        data_bytes[i] = v

    # Split blocks & compute RS ECC
    blocks_d: list[list[int]] = []
    blocks_e: list[list[int]] = []
    pos = 0
    for _ in range(g1_b):
        blk = data_bytes[pos : pos + g1_d]
        pos += g1_d
        blocks_d.append(blk)
        blocks_e.append(_rs_encode(blk, ecc_pb))
    for _ in range(g2_b):
        blk = data_bytes[pos : pos + g2_d]
        pos += g2_d
        blocks_d.append(blk)
        blocks_e.append(_rs_encode(blk, ecc_pb))

    interleaved: list[int] = []
    max_d = max(len(b) for b in blocks_d)
    for i in range(max_d):
        for blk in blocks_d:
            if i < len(blk):
                interleaved.append(blk[i])
    for i in range(ecc_pb):
        for eblk in blocks_e:
            interleaved.append(eblk[i])

    all_bits: list[int] = []
    for byte in interleaved:
        for sh in range(7, -1, -1):
            all_bits.append((byte >> sh) & 1)

    size = ver * 4 + 17
    mod = [[False] * size for _ in range(size)]
    func = [[False] * size for _ in range(size)]

    def _set_func(r: int, c: int, val: bool):
        mod[r][c] = val
        func[r][c] = True

    def _draw_finder(r0: int, c0: int):
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                rr, cc = r0 + dr, c0 + dc
                if 0 <= rr < size and 0 <= cc < size:
                    inside = (0 <= dr <= 6 and 0 <= dc <= 6)
                    border = inside and (dr in (0, 6) or dc in (0, 6) or (2 <= dr <= 4 and 2 <= dc <= 4))
                    _set_func(rr, cc, border)

    _draw_finder(0, 0)
    _draw_finder(0, size - 7)
    _draw_finder(size - 7, 0)

    # Alignment patterns
    for r_c in align_pos:
        for c_c in align_pos:
            if func[r_c][c_c]:
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    _set_func(r_c + dr, c_c + dc, max(abs(dr), abs(dc)) != 1)

    # Timing & dark module
    for i in range(8, size - 8):
        val = (i % 2 == 0)
        if not func[6][i]:
            _set_func(6, i, val)
        if not func[i][6]:
            _set_func(i, 6, val)
    _set_func(size - 8, 8, True)

    # Reserve format bits
    for i in range(9):
        if not func[8][i]:
            func[8][i] = True
        if not func[i][8]:
            func[i][8] = True
    for i in range(size - 8, size):
        func[8][i] = True
    for i in range(size - 7, size):
        func[i][8] = True

    # Version info (>= 7)
    if ver >= 7:
        vbits = _VERSION_INFO_BITS[ver]
        for i in range(18):
            bit = bool((vbits >> i) & 1)
            r = i // 3
            c = size - 11 + (i % 3)
            _set_func(r, c, bit)
            _set_func(c, r, bit)

    # Place data bits zig-zag
    bidx = 0
    up = True
    col = size - 1
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(size - 1, -1, -1) if up else range(size)
        for r in rows:
            for dc in (0, -1):
                c = col + dc
                if not func[r][c]:
                    bit = bool(all_bits[bidx]) if bidx < len(all_bits) else False
                    mod[r][c] = bit
                    bidx += 1
        up = not up
        col -= 2

    def _apply_mask_and_format(mask_id: int) -> tuple[list[list[bool]], int]:
        m = [list(row) for row in mod]
        for r in range(size):
            for c in range(size):
                if func[r][c]:
                    continue
                inv = False
                if mask_id == 0:
                    inv = (r + c) % 2 == 0
                elif mask_id == 1:
                    inv = r % 2 == 0
                elif mask_id == 2:
                    inv = c % 3 == 0
                elif mask_id == 3:
                    inv = (r + c) % 3 == 0
                elif mask_id == 4:
                    inv = ((r // 2) + (c // 3)) % 2 == 0
                elif mask_id == 5:
                    inv = ((r * c) % 2 + (r * c) % 3) == 0
                elif mask_id == 6:
                    inv = (((r * c) % 2 + (r * c) % 3) % 2) == 0
                elif mask_id == 7:
                    inv = (((r + c) % 2 + (r * c) % 3) % 2) == 0
                if inv:
                    m[r][c] = not m[r][c]

        # Compute BCH(15,5) format bits for ECC-L (01) + mask_id
        data5 = (0b01 << 3) | mask_id
        rem = data5 << 10
        for sh in range(14, 9, -1):
            if (rem >> sh) & 1:
                rem ^= (0b10100110111 << (sh - 10))
        fmt = ((data5 << 10) | rem) ^ 0b101010000010010

        for i in range(6):
            bit = bool((fmt >> i) & 1)
            m[8][i] = bit
            m[size - 1 - i][8] = bit
        m[8][7] = bool((fmt >> 6) & 1)
        m[size - 7][8] = bool((fmt >> 6) & 1)
        m[8][8] = bool((fmt >> 7) & 1)
        m[8][size - 8] = bool((fmt >> 7) & 1)
        m[7][8] = bool((fmt >> 8) & 1)
        m[8][size - 7] = bool((fmt >> 8) & 1)
        for i in range(9, 15):
            bit = bool((fmt >> i) & 1)
            m[14 - i][8] = bit
            m[8][size - 15 + i] = bit

        # Penalty score (Rule 1 + Rule 4 lightweight selection)
        pen = 0
        for r in range(size):
            run = 1
            for c in range(1, size):
                if m[r][c] == m[r][c - 1]:
                    run += 1
                    if run == 5:
                        pen += 3
                    elif run > 5:
                        pen += 1
                else:
                    run = 1
        for c in range(size):
            run = 1
            for r in range(1, size):
                if m[r][c] == m[r - 1][c]:
                    run += 1
                    if run == 5:
                        pen += 3
                    elif run > 5:
                        pen += 1
                else:
                    run = 1
        dark = sum(1 for row in m for cell in row if cell)
        pen += abs((dark * 100 // (size * size)) - 50) // 5 * 10
        return m, pen

    best_m = None
    best_pen = 10**9
    for mid in range(8):
        cand, pen = _apply_mask_and_format(mid)
        if pen < best_pen:
            best_pen = pen
            best_m = cand
    return best_m


def make_qr_data_uri(payload: str) -> str:
    """Render payload into a self-contained SVG data URI (never calls any external server)."""
    m = _make_qr_matrix(payload)
    n = len(m)
    quiet = 2
    dim = n + quiet * 2
    rects = []
    for r, row in enumerate(m):
        for c, cell in enumerate(row):
            if cell:
                rects.append(f'<rect x="{c + quiet}" y="{r + quiet}" width="1" height="1"/>')
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {dim} {dim}" shape-rendering="crispEdges">'
        f'<rect width="{dim}" height="{dim}" fill="#ffffff"/>'
        f'<g fill="#09090f">{"".join(rects)}</g>'
        f'</svg>'
    )
    b64 = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{b64}"
