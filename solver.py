_W16 = b"#" * 16
_D16 = b"." * 16


def _peel(chunk: bytes, w: int, n: int, start: int, target: int) -> tuple[int, int, int]:
    nxt = -1
    cnt = 0
    for p in (start + 1, start - 1, start + w, start - w):
        if 0 <= p < n and chunk[p] != 35 and chunk[p] != 10:
            nxt = p
            cnt += 1
    if cnt != 1:
        return start, 0, -1 if cnt == 0 else 0
    w16 = _W16
    d16 = _D16
    rdn = n - w
    cur = start
    d = 0
    while True:
        prev = cur
        cur = nxt
        d += 1
        if cur == target:
            return cur, d, 1
        step = cur - prev
        if step == 1:
            while cur + 17 <= n and chunk[cur + 1 : cur + 17] == d16 and (cur < w or chunk[cur - w : cur - w + 16] == w16) and (cur >= rdn or chunk[cur + w : cur + w + 16] == w16):
                cur += 16
                d += 16
                prev = cur - 1
        elif step == -1:
            while cur >= 16 and chunk[cur - 16 : cur] == d16 and (cur < w + 15 or chunk[cur - w - 15 : cur - w + 1] == w16) and (cur + w >= n or chunk[cur + w - 15 : cur + w + 1] == w16):
                cur -= 16
                d += 16
                prev = cur + 1
        nxt = -1
        cnt = 0
        for p in (cur + 1, cur - 1, cur + w, cur - w):
            if p != prev and 0 <= p < n and chunk[p] != 35 and chunk[p] != 10:
                nxt = p
                cnt += 1
        if cnt != 1:
            return cur, d, -1 if cnt == 0 else 0


def _dp_slotted(get_strip, dim: int, p0: int, q0: int, p1: int, q1: int, wp: int, trans: bytes) -> int | None:
    if p0 > p1:
        p0, q0, p1, q1 = p1, q1, p0, q0
    if p0 == p1:
        s = get_strip(p0)
        if (p0 & 1) != wp:
            return abs(q0 - q1) if s.find(35) == -1 else None
        lo, hi = (q0, q1) if q0 < q1 else (q1, q0)
        if s.find(35, lo, hi + 1) == -1:
            return hi - lo
        return hi - lo + 2 if (p0 > 0 and get_strip(p0 - 1).find(35) == -1) or (p0 + 1 < dim and get_strip(p0 + 1).find(35) == -1) else None
    extra = 0
    if (p0 & 1) == wp:
        if get_strip(p0 + 1).find(35) != -1:
            return None
        p0 += 1
        extra += 1
    if (p1 & 1) == wp:
        if get_strip(p1 - 1).find(35) != -1:
            return None
        p1 -= 1
        extra += 1
    if p0 > p1 or any(get_strip(i).find(35) != -1 for i in range(p0, p1 + 1, 2)):
        return None
    if p0 == p1:
        return extra + abs(q0 - q1)
    states = [(q0, extra)]
    for b in range(p0 + 1, p1, 2):
        strip = get_strip(b)
        opens = len(strip) - strip.count(35)
        if opens == 0:
            return -1
        if opens > 12:
            return None
        ts = strip.translate(trans)
        nxt = []
        j = ts.find(49)
        while j != -1:
            nxt.append((j, min(ds + abs(j - ps) for ps, ds in states) + 2))
            j = ts.find(49, j + 1)
        states = nxt
    return min(ds + abs(q1 - ps) for ps, ds in states)


def solve_large(data: bytes, trans: bytes) -> bytes:
    nl = data.find(10)
    t = int(data[:nl])
    pos = nl + 1
    out = []
    int_fn = int
    n_len = len(data)
    peel = _peel
    dp_slotted = _dp_slotted

    for _ in range(t):
        nl = data.find(10, pos)
        sp = data.find(32, pos, nl)
        r = int_fn(data[pos:sp])
        c = int_fn(data[sp + 1 : nl])
        w = c + 1
        start = nl + 1
        n = r * w
        end = start + n
        chunk = data[start:end] if end <= n_len else data[start:n_len] + b"\n"
        pos = end

        s_idx = chunk.find(83)
        e_idx = chunk.find(69)
        if s_idx - e_idx in (1, -1, w, -w):
            out.append("1")
            continue

        base = 0
        if n >= 500:
            s_idx, ds, st = peel(chunk, w, n, s_idx, e_idx)
            if st:
                out.append("-1" if st == -1 else str(ds))
                continue
            e_idx, de, st = peel(chunk, w, n, e_idx, s_idx)
            if st:
                out.append("-1" if st == -1 else str(ds + de))
                continue
            base = ds + de
            if s_idx == e_idx:
                out.append(str(base))
                continue
            if s_idx - e_idx in (1, -1, w, -w):
                out.append(str(base + 1))
                continue

        sr, sc = divmod(s_idx, w)
        er, ec = divmod(e_idx, w)
        dr_abs = abs(er - sr)
        dr = w if er >= sr else -w
        dc_abs = abs(ec - sc)
        dc = 1 if ec >= sc else -1
        manh = dr_abs + dc_abs

        # Fast inline greedy Manhattan (2 passes)
        hit = False
        for d1, r1, d2, r2 in ((dc, dc_abs, dr, dr_abs), (dr, dr_abs, dc, dc_abs)):
            p = s_idx
            a, b_rem = r1, r2
            while a or b_rem:
                if a and chunk[p + d1] != 35:
                    p += d1
                    a -= 1
                elif b_rem and chunk[p + d2] != 35:
                    p += d2
                    b_rem -= 1
                else:
                    break
            else:
                out.append(str(base + manh))
                hit = True
                break
        if hit:
            continue

        # O(1) memchr probe for horizontal or vertical slotted/serpentine mazes
        sa = None
        if r >= 8 and c >= 15:
            b0 = ((r >> 1) & ~1) * w
            if chunk.find(35, b0, b0 + c) == -1 and chunk.count(35, b0 + w, b0 + w + c) * 10 >= c * 8:
                sa = dp_slotted(lambda row: chunk[row * w : row * w + c], r, sr, sc, er, ec, 1, trans)
            elif chunk.find(35, b0 + w, b0 + w + c) == -1 and chunk.count(35, b0, b0 + c) * 10 >= c * 8:
                sa = dp_slotted(lambda row: chunk[row * w : row * w + c], r, sr, sc, er, ec, 0, trans)
        if sa is None and c >= 8 and r >= 15:
            mc = (c >> 1) & ~1
            if chunk[mc::w].find(35) == -1 and chunk[mc + 1 :: w].count(35) * 10 >= r * 8:
                sa = dp_slotted(lambda col: chunk[col::w], c, sc, sr, ec, er, 1, trans)
            elif chunk[mc + 1 :: w].find(35) == -1 and chunk[mc::w].count(35) * 10 >= r * 8:
                sa = dp_slotted(lambda col: chunk[col::w], c, sc, sr, ec, er, 0, trans)
        if sa is not None:
            out.append("-1" if sa == -1 else str(base + sa))
            continue

        flipped = sr + er < r
        if flipped:
            chunk = chunk[::-1]
            s_idx = n - 1 - s_idx
            e_idx = n - 1 - e_idx
            sr, sc = divmod(s_idx, w)
            er, ec = divmod(e_idx, w)

        if (w & 1) == 0:
            chunk = chunk.replace(b"\n", b"##")
            w += 1
            off = 1 if flipped else 0
            s_idx = sr * w + sc + off
            e_idx = er * w + ec + off
            n = r * w

        if n & 1:
            chunk += b"#"
            n += 1
        half = n >> 1
        k = w >> 1
        k1 = k + 1

        tchunk = chunk.translate(trans)
        free0 = int_fn(tchunk[::2], 2)
        free1 = int_fn(tchunk[1::2], 2)

        sp_par = s_idx & 1
        ep_par = e_idx & 1
        f = 1 << (half - 1 - (s_idx >> 1))
        b = 1 << (half - 1 - (e_idx >> 1))

        steps = 0
        if sp_par != ep_par:
            f = (f | (f << 1) | (f << k1) | (f >> k)) & free1 if sp_par == 0 else (f | (f >> 1) | (f << k) | (f >> k1)) & free0
            f_par = 1 - sp_par
            steps = 1
            if not f:
                out.append("-1")
                continue
            if f & b:
                out.append(str(base + 1))
                continue
        else:
            f_par = sp_par

        if f_par == 1:
            f = (f | (f >> 1) | (f << k) | (f >> k1)) & free0
            b = (b | (b >> 1) | (b << k) | (b >> k1)) & free0
            steps += 2
            if f & b:
                out.append(str(base + steps))
                continue
            if not f or not b:
                out.append("-1")
                continue

        # 8x unrolled half-width bipartite BiBFS with early pocket check & blind skip
        ans = -1
        pf = f
        pb = b
        chk_gap = 1
        cnt_chk = 0
        while True:
            f = (f | (f << 1) | (f << k1) | (f >> k)) & free1
            b = (b | (b << 1) | (b << k1) | (b >> k)) & free1
            steps += 2
            if f & b:
                ans = steps
                break
            f = (f | (f >> 1) | (f << k) | (f >> k1)) & free0
            b = (b | (b >> 1) | (b << k) | (b >> k1)) & free0
            steps += 2
            if f & b:
                ans = steps
                break
            f = (f | (f << 1) | (f << k1) | (f >> k)) & free1
            b = (b | (b << 1) | (b << k1) | (b >> k)) & free1
            steps += 2
            if f & b:
                ans = steps
                break
            f = (f | (f >> 1) | (f << k) | (f >> k1)) & free0
            b = (b | (b >> 1) | (b << k) | (b >> k1)) & free0
            steps += 2
            if f & b:
                ans = steps
                break
            cnt_chk += 1
            if cnt_chk >= chk_gap:
                if f == pf or b == pb:
                    break
                pf = f
                pb = b
                cnt_chk = 0
                if chk_gap < 8:
                    chk_gap <<= 1

        out.append("-1" if ans == -1 else str(base + ans))

    return ("\n".join(out) + "\n").encode()
