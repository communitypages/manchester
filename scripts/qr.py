"""Tiny QR code maker (no extra packages). Byte mode, error correction level M, versions 1-6.

    qr.svg('https://communitypages.org.uk')  ->  '<svg ...>...</svg>'
"""

# (data codewords per block, number of blocks, EC codewords per block) for level M
_M = {1: (16, 1, 10), 2: (28, 1, 16), 3: (44, 1, 26), 4: (32, 2, 18), 5: (43, 2, 24), 6: (27, 4, 16)}

_EXP = [0] * 512
_LOG = [0] * 256
_x = 1
for _i in range(255):
    _EXP[_i] = _x
    _LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _EXP[_i] = _EXP[_i - 255]


def _mul(a, b):
    return 0 if a == 0 or b == 0 else _EXP[_LOG[a] + _LOG[b]]


def _ec(data, n):
    gen = [1]
    for i in range(n):
        nxt = [0] * (len(gen) + 1)
        for j, g in enumerate(gen):
            nxt[j] ^= g
            nxt[j + 1] ^= _mul(g, _EXP[i])
        gen = nxt
    rem = list(data) + [0] * n
    for i in range(len(data)):
        c = rem[i]
        if c:
            for j in range(1, len(gen)):
                rem[i + j] ^= _mul(gen[j], c)
    return rem[len(data):]


def _codewords(text):
    b = text.encode('utf-8')
    for v in range(1, 7):
        dc, nb, ecn = _M[v]
        if len(b) + 2 <= dc * nb:
            break
    else:
        raise ValueError('text too long for this QR maker')
    bits = '0100' + format(len(b), '08b') + ''.join(format(c, '08b') for c in b)
    cap = dc * nb * 8
    bits += '0' * min(4, cap - len(bits))
    bits += '0' * (-len(bits) % 8)
    data = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]
    i = 0
    while len(data) < dc * nb:
        data.append((0xEC, 0x11)[i % 2])
        i += 1
    blocks = [data[i * dc:(i + 1) * dc] for i in range(nb)]
    ecs = [_ec(bl, ecn) for bl in blocks]
    out = [bl[i] for i in range(dc) for bl in blocks] + [e[i] for i in range(ecn) for e in ecs]
    return v, out


def _format_bits(mask):
    d = (0 << 3) | mask  # level M = 00
    r = d << 10
    for i in range(14, 9, -1):
        if r >> i & 1:
            r ^= 0x537 << (i - 10)
    return ((d << 10) | r) ^ 0x5412


_MASKS = [lambda r, c: (r + c) % 2 == 0, lambda r, c: r % 2 == 0, lambda r, c: c % 3 == 0,
          lambda r, c: (r + c) % 3 == 0, lambda r, c: (r // 2 + c // 3) % 2 == 0,
          lambda r, c: (r * c) % 2 + (r * c) % 3 == 0, lambda r, c: ((r * c) % 2 + (r * c) % 3) % 2 == 0,
          lambda r, c: ((r + c) % 2 + (r * c) % 3) % 2 == 0]


def _penalty(m):
    n = len(m)
    p = 0
    for grid in (m, [list(col) for col in zip(*m)]):
        for row in grid:
            run = 1
            for i in range(1, n):
                if row[i] == row[i - 1]:
                    run += 1
                else:
                    if run >= 5: p += run - 2
                    run = 1
            if run >= 5: p += run - 2
            s = ''.join('1' if x else '0' for x in row)
            p += 40 * (s.count('10111010000') + s.count('00001011101'))
    for r in range(n - 1):
        for c in range(n - 1):
            if m[r][c] == m[r][c + 1] == m[r + 1][c] == m[r + 1][c + 1]:
                p += 3
    dark = sum(map(sum, m))
    p += 10 * (abs(dark * 20 // (n * n) - 10))
    return p


def matrix(text):
    v, cw = _codewords(text)
    n = 17 + 4 * v
    m = [[0] * n for _ in range(n)]
    fixed = [[False] * n for _ in range(n)]

    def put(r, c, val):
        m[r][c] = 1 if val else 0
        fixed[r][c] = True

    for (r0, c0) in ((0, 0), (0, n - 7), (n - 7, 0)):
        for r in range(-1, 8):
            for c in range(-1, 8):
                rr, cc = r0 + r, c0 + c
                if 0 <= rr < n and 0 <= cc < n:
                    on = 0 <= r <= 6 and 0 <= c <= 6 and (r in (0, 6) or c in (0, 6) or (2 <= r <= 4 and 2 <= c <= 4))
                    put(rr, cc, on)
    for i in range(8, n - 8):
        put(6, i, i % 2 == 0)
        put(i, 6, i % 2 == 0)
    if v >= 2:
        a = 4 * v + 10
        for r in range(-2, 3):
            for c in range(-2, 3):
                put(a + r, a + c, max(abs(r), abs(c)) != 1)
    put(n - 8, 8, 1)  # dark module
    for i in range(9):  # reserve format areas
        if not fixed[8][i]: fixed[8][i] = True
        if not fixed[i][8]: fixed[i][8] = True
    for i in range(8):
        fixed[8][n - 1 - i] = True
        fixed[n - 1 - i][8] = True

    bits = ''.join(format(c, '08b') for c in cw)
    idx = 0
    up = True
    c = n - 1
    while c > 0:
        if c == 6: c -= 1
        rows = range(n - 1, -1, -1) if up else range(n)
        for r in rows:
            for cc in (c, c - 1):
                if not fixed[r][cc]:
                    m[r][cc] = int(bits[idx]) if idx < len(bits) else 0
                    idx += 1
        up = not up
        c -= 2

    best = None
    for k, fn in enumerate(_MASKS):
        t = [row[:] for row in m]
        for r in range(n):
            for cc in range(n):
                if not fixed[r][cc] and fn(r, cc):
                    t[r][cc] ^= 1
        f = _format_bits(k)
        bit = lambda i: (f >> i) & 1
        for i in range(6): t[i][8] = bit(i)
        t[7][8] = bit(6); t[8][8] = bit(7); t[8][7] = bit(8)
        for i in range(9, 15): t[8][14 - i] = bit(i)
        for i in range(8): t[8][n - 1 - i] = bit(i)
        for i in range(8, 15): t[n - 15 + i][8] = bit(i)
        t[n - 8][8] = 1
        s = _penalty(t)
        if best is None or s < best[0]:
            best = (s, t)
    return best[1]


def svg(text, colour='#15302B'):
    m = matrix(text)
    n = len(m)
    d = ''.join(f'M{c + 4} {r + 4}h1v1h-1z' for r in range(n) for c in range(n) if m[r][c])
    return (f'<svg viewBox="0 0 {n + 8} {n + 8}" shape-rendering="crispEdges" role="img" aria-label="QR code">'
            f'<rect width="100%" height="100%" fill="#fff"/><path fill="{colour}" d="{d}"/></svg>')
