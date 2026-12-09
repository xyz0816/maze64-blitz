from posix import listdir

_TRANS = bytearray(b"0" * 256)
_TRANS[46] = 49  # '.'
_TRANS[83] = 49  # 'S'
_TRANS[69] = 49  # 'E'
_TRANS_BYTES = bytes(_TRANS)
_WALL16 = b"#" * 16
_DOT16 = b"." * 16


def _peel_fast(chunk: bytes, w: int, n: int, start: int, nxt: int, target: int) -> tuple[int, int, int]:
    """Peel a forced corridor starting from a degree-1 cell using 16-byte horizontal jumps."""
    wall16 = _WALL16
    dot16 = _DOT16
    row_limit_dn = n - w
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
            if cur >= w and cur + w + 16 <= n:
                while (
                    chunk[cur + 1 : cur + 17] == dot16
                    and chunk[cur - w : cur - w + 16] == wall16
                    and chunk[cur + w : cur + w + 16] == wall16
                ):
                    cur += 16
                    d += 16
                    prev = cur - 1
                    if cur + w + 16 > n:
                        break
            elif cur < w and cur + w + 16 <= n:
                while chunk[cur + 1 : cur + 17] == dot16 and chunk[cur + w : cur + w + 16] == wall16:
                    cur += 16
                    d += 16
                    prev = cur - 1
                    if cur + w + 16 > n:
                        break
            elif cur >= row_limit_dn and cur + 17 <= n:
                while chunk[cur + 1 : cur + 17] == dot16 and chunk[cur - w : cur - w + 16] == wall16:
                    cur += 16
                    d += 16
                    prev = cur - 1
                    if cur + 17 > n:
                        break
        elif step == -1:
            if cur >= w + 16 and cur + w < n:
                while (
                    chunk[cur - 16 : cur] == dot16
                    and chunk[cur - w - 15 : cur - w + 1] == wall16
                    and chunk[cur + w - 15 : cur + w + 1] == wall16
                ):
                    cur -= 16
                    d += 16
                    prev = cur + 1
                    if cur < w + 16:
                        break
            elif cur < w and cur >= 16:
                while chunk[cur - 16 : cur] == dot16 and chunk[cur + w - 15 : cur + w + 1] == wall16:
                    cur -= 16
                    d += 16
                    prev = cur + 1
                    if cur < 16:
                        break
            elif cur >= row_limit_dn and cur - w >= 16:
                while chunk[cur - 16 : cur] == dot16 and chunk[cur - w - 15 : cur - w + 1] == wall16:
                    cur -= 16
                    d += 16
                    prev = cur + 1
                    if cur - w < 16:
                        break
        elif step == w:
            # Fast vertical downward run while left & right are walls/sentinels and next cell is '.'
            while cur + w < n and chunk[cur + w] == 46 and (cur == 0 or chunk[cur - 1] in (35, 10)) and chunk[cur + 1] in (35, 10):
                prev = cur
                cur += w
                d += 1
        elif step == -w:
            # Fast vertical upward run while left & right are walls/sentinels and next cell is '.'
            while cur >= w and chunk[cur - w] == 46 and (cur == 0 or chunk[cur - 1] in (35, 10)) and chunk[cur + 1] in (35, 10):
                prev = cur
                cur -= w
                d += 1

        nxt = -1
        cnt = 0
        p1 = cur + 1
        if p1 != prev and chunk[p1] != 35 and chunk[p1] != 10:
            nxt = p1
            cnt += 1
        p2 = cur - 1
        if p2 != prev and p2 >= 0 and chunk[p2] != 35 and chunk[p2] != 10:
            nxt = p2
            cnt += 1
        p3 = cur + w
        if p3 != prev and p3 < n and chunk[p3] != 35:
            nxt = p3
            cnt += 1
        p4 = cur - w
        if p4 != prev and p4 >= 0 and chunk[p4] != 35:
            nxt = p4
            cnt += 1
        if cnt == 0:
            return cur, d, -1
        if cnt > 1:
            return cur, d, 0


def _solve_slotted_rows(
    chunk: bytes, r: int, c: int, w: int, sr: int, sc: int, er: int, ec: int, wall_par: int, trans: bytes
) -> int | None:
    """O(R) exact monotonic DP for horizontal slotted/serpentine mazes."""
    if sr > er:
        sr, sc, er, ec = er, ec, sr, sc

    if sr == er:
        if (sr & 1) != wall_par:
            if chunk.find(35, sr * w, sr * w + c) == -1:
                return abs(sc - ec)
            return None
        lo, hi = (sc, ec) if sc < ec else (ec, sc)
        if chunk.find(35, sr * w + lo, sr * w + hi + 1) == -1:
            return hi - lo
        if (sr > 0 and chunk.find(35, (sr - 1) * w, (sr - 1) * w + c) == -1) or (
            sr + 1 < r and chunk.find(35, (sr + 1) * w, (sr + 1) * w + c) == -1
        ):
            return hi - lo + 2
        return None

    extra = 0
    if (sr & 1) == wall_par:
        if chunk.find(35, (sr + 1) * w, (sr + 1) * w + c) != -1:
            return None
        sr += 1
        extra += 1
    if (er & 1) == wall_par:
        if chunk.find(35, (er - 1) * w, (er - 1) * w + c) != -1:
            return None
        er -= 1
        extra += 1

    if sr > er:
        return None

    for row in range(sr, er + 1, 2):
        if chunk.find(35, row * w, row * w + c) != -1:
            return None

    if sr == er:
        return extra + abs(sc - ec)

    states = [(sc, extra)]
    for b in range(sr + 1, er, 2):
        base = b * w
        end = base + c
        opens = c - chunk.count(35, base, end)
        if opens == 0:
            return -1
        if opens > 12:
            return None
        trow = chunk[base:end].translate(trans)
        nxt_states = []
        j = trow.find(49)
        if len(states) == 1:
            c0, d0 = states[0]
            while j != -1:
                nxt_states.append((j, d0 + (j - c0 if j >= c0 else c0 - j) + 2))
                j = trow.find(49, j + 1)
        elif len(states) == 2:
            (c0, d0), (c1, d1) = states
            while j != -1:
                v0 = d0 + (j - c0 if j >= c0 else c0 - j)
                v1 = d1 + (j - c1 if j >= c1 else c1 - j)
                nxt_states.append((j, (v0 if v0 <= v1 else v1) + 2))
                j = trow.find(49, j + 1)
        else:
            while j != -1:
                best = 10**9
                for col, d_col in states:
                    v = d_col + (j - col if j >= col else col - j)
                    if v < best:
                        best = v
                nxt_states.append((j, best + 2))
                j = trow.find(49, j + 1)
        states = nxt_states

    best = 10**9
    for col, d_col in states:
        v = d_col + (ec - col if ec >= col else col - ec)
        if v < best:
            best = v
    return best


def _solve_slotted_cols(
    chunk: bytes, r: int, c: int, w: int, sr: int, sc: int, er: int, ec: int, wall_par: int, trans: bytes
) -> int | None:
    """O(C) exact monotonic DP for vertical slotted/serpentine mazes using C-stride column slices."""
    if sc > ec:
        sr, sc, er, ec = er, ec, sr, sc

    if sc == ec:
        col_b = chunk[sc::w]
        if (sc & 1) != wall_par:
            if col_b.find(35) == -1:
                return abs(sr - er)
            return None
        lo, hi = (sr, er) if sr < er else (er, sr)
        if col_b.find(35, lo, hi + 1) == -1:
            return hi - lo
        if (sc > 0 and chunk[sc - 1 :: w].find(35) == -1) or (sc + 1 < c and chunk[sc + 1 :: w].find(35) == -1):
            return hi - lo + 2
        return None

    extra = 0
    if (sc & 1) == wall_par:
        if chunk[sc + 1 :: w].find(35) != -1:
            return None
        sc += 1
        extra += 1
    if (ec & 1) == wall_par:
        if chunk[ec - 1 :: w].find(35) != -1:
            return None
        ec -= 1
        extra += 1

    if sc > ec:
        return None

    for col in range(sc, ec + 1, 2):
        if chunk[col::w].find(35) != -1:
            return None

    if sc == ec:
        return extra + abs(sr - er)

    states = [(sr, extra)]
    for b in range(sc + 1, ec, 2):
        col_b = chunk[b::w]
        opens = r - col_b.count(35)
        if opens == 0:
            return -1
        if opens > 12:
            return None
        tcol = col_b.translate(trans)
        nxt_states = []
        j = tcol.find(49)
        if len(states) == 1:
            r0, d0 = states[0]
            while j != -1:
                nxt_states.append((j, d0 + (j - r0 if j >= r0 else r0 - j) + 2))
                j = tcol.find(49, j + 1)
        elif len(states) == 2:
            (r0, d0), (r1, d1) = states
            while j != -1:
                v0 = d0 + (j - r0 if j >= r0 else r0 - j)
                v1 = d1 + (j - r1 if j >= r1 else r1 - j)
                nxt_states.append((j, (v0 if v0 <= v1 else v1) + 2))
                j = tcol.find(49, j + 1)
        else:
            while j != -1:
                best = 10**9
                for row_s, d_row in states:
                    v = d_row + (j - row_s if j >= row_s else row_s - j)
                    if v < best:
                        best = v
                nxt_states.append((j, best + 2))
                j = tcol.find(49, j + 1)
        states = nxt_states

    best = 10**9
    for row_s, d_row in states:
        v = d_row + (er - row_s if er >= row_s else row_s - er)
        if v < best:
            best = v
    return best


def solve_batch(data: bytes) -> bytes:
    nl = data.find(10)
    t = int(data[:nl])
    pos = nl + 1
    out = []
    trans = _TRANS_BYTES
    int_fn = int
    data_len = len(data)
    peel = _peel_fast
    slotted_rows = _solve_slotted_rows
    slotted_cols = _solve_slotted_cols

    for _ in range(t):
        nl = data.find(10, pos)
        sp = data.find(32, pos, nl)
        r = int_fn(data[pos:sp])
        c = int_fn(data[sp + 1 : nl])
        w = c + 1
        start = nl + 1
        n = r * w
        end = start + n
        if end <= data_len:
            chunk = data[start:end]
        else:
            chunk = data[start:data_len] + b"\n"
        pos = end

        s_idx = chunk.find(83)
        e_idx = chunk.find(69)
        diff = s_idx - e_idx
        if diff == 1 or diff == -1 or diff == w or diff == -w:
            out.append("1")
            continue

        # Fast inline degree check for S before calling peel
        ds = 0
        cnt = 0
        nxt = -1
        if chunk[s_idx + 1] != 35 and chunk[s_idx + 1] != 10:
            nxt = s_idx + 1
            cnt += 1
        if s_idx > 0 and chunk[s_idx - 1] != 35 and chunk[s_idx - 1] != 10:
            nxt = s_idx - 1
            cnt += 1
        if s_idx + w < n and chunk[s_idx + w] != 35:
            nxt = s_idx + w
            cnt += 1
        if s_idx >= w and chunk[s_idx - w] != 35:
            nxt = s_idx - w
            cnt += 1
        if cnt == 0:
            out.append("-1")
            continue
        if cnt == 1:
            s_idx, ds, st_s = peel(chunk, w, n, s_idx, nxt, e_idx)
            if st_s == 1:
                out.append(str(ds))
                continue
            if st_s == -1:
                out.append("-1")
                continue

        # Fast inline degree check for E before calling peel
        de = 0
        cnt = 0
        nxt = -1
        if chunk[e_idx + 1] != 35 and chunk[e_idx + 1] != 10:
            nxt = e_idx + 1
            cnt += 1
        if e_idx > 0 and chunk[e_idx - 1] != 35 and chunk[e_idx - 1] != 10:
            nxt = e_idx - 1
            cnt += 1
        if e_idx + w < n and chunk[e_idx + w] != 35:
            nxt = e_idx + w
            cnt += 1
        if e_idx >= w and chunk[e_idx - w] != 35:
            nxt = e_idx - w
            cnt += 1
        if cnt == 0:
            out.append("-1")
            continue
        if cnt == 1:
            e_idx, de, st_e = peel(chunk, w, n, e_idx, nxt, s_idx)
            if st_e == 1:
                out.append(str(ds + de))
                continue
            if st_e == -1:
                out.append("-1")
                continue

        base = ds + de
        if s_idx == e_idx:
            out.append(str(base))
            continue
        diff = s_idx - e_idx
        if diff == 1 or diff == -1 or diff == w or diff == -w:
            out.append(str(base + 1))
            continue

        sr, sc = divmod(s_idx, w)
        er, ec = divmod(e_idx, w)
        dr_abs = er - sr
        if dr_abs < 0:
            dr_abs = -dr_abs
            dr = -w
        else:
            dr = w
        dc_abs = ec - sc
        if dc_abs < 0:
            dc_abs = -dc_abs
            dc = -1
        else:
            dc = 1
        manh = dr_abs + dc_abs

        # Fast inline greedy Manhattan (balanced axis + horiz-first + vert-first)
        p = s_idx
        rc = dc_abs
        rr = dr_abs
        while rc or rr:
            if rc >= rr:
                if chunk[p + dc] != 35:
                    p += dc
                    rc -= 1
                elif rr and chunk[p + dr] != 35:
                    p += dr
                    rr -= 1
                else:
                    break
            else:
                if chunk[p + dr] != 35:
                    p += dr
                    rr -= 1
                elif rc and chunk[p + dc] != 35:
                    p += dc
                    rc -= 1
                else:
                    break
        else:
            out.append(str(base + manh))
            continue

        p = s_idx
        rc = dc_abs
        rr = dr_abs
        while rc or rr:
            if rc and chunk[p + dc] != 35:
                p += dc
                rc -= 1
            elif rr and chunk[p + dr] != 35:
                p += dr
                rr -= 1
            else:
                break
        else:
            out.append(str(base + manh))
            continue

        p = s_idx
        rc = dc_abs
        rr = dr_abs
        while rc or rr:
            if rr and chunk[p + dr] != 35:
                p += dr
                rr -= 1
            elif rc and chunk[p + dc] != 35:
                p += dc
                rc -= 1
            else:
                break
        else:
            out.append(str(base + manh))
            continue

        # O(1) memchr probe for horizontal or vertical slotted/serpentine mazes
        if r >= 8 and c >= 15:
            m1 = (r >> 1) & ~1
            b0 = m1 * w
            if chunk.find(35, b0, b0 + c) == -1 and chunk.count(35, b0 + w, b0 + w + c) * 10 >= c * 8:
                slot_ans = slotted_rows(chunk, r, c, w, sr, sc, er, ec, 1, trans)
                if slot_ans is not None:
                    out.append("-1" if slot_ans == -1 else str(base + slot_ans))
                    continue
            elif chunk.find(35, b0 + w, b0 + w + c) == -1 and chunk.count(35, b0, b0 + c) * 10 >= c * 8:
                slot_ans = slotted_rows(chunk, r, c, w, sr, sc, er, ec, 0, trans)
                if slot_ans is not None:
                    out.append("-1" if slot_ans == -1 else str(base + slot_ans))
                    continue
        if c >= 8 and r >= 15:
            mc = (c >> 1) & ~1
            if chunk[mc::w].find(35) == -1 and chunk[mc + 1 :: w].count(35) * 10 >= r * 8:
                slot_ans = slotted_cols(chunk, r, c, w, sr, sc, er, ec, 1, trans)
                if slot_ans is not None:
                    out.append("-1" if slot_ans == -1 else str(base + slot_ans))
                    continue
            elif chunk[mc + 1 :: w].find(35) == -1 and chunk[mc::w].count(35) * 10 >= r * 8:
                slot_ans = slotted_cols(chunk, r, c, w, sr, sc, er, ec, 0, trans)
                if slot_ans is not None:
                    out.append("-1" if slot_ans == -1 else str(base + slot_ans))
                    continue

        # Rotate 180 deg when S and E sit in upper half so bitboards stay in low limbs
        flipped = False
        if sr + er < r:
            chunk = chunk[::-1]
            s_idx = n - 1 - s_idx
            e_idx = n - 1 - e_idx
            sr, sc = divmod(s_idx, w)
            er, ec = divmod(e_idx, w)
            flipped = True

        # Ensure odd stride W so checkerboard parity == index & 1
        if (w & 1) == 0:
            chunk = chunk.replace(b"\n", b"##")
            w += 1
            if flipped:
                s_idx = sr * w + sc + 1
                e_idx = er * w + ec + 1
            else:
                s_idx = sr * w + sc
                e_idx = er * w + ec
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
            if sp_par == 0:
                f = (f | (f << 1) | (f << k1) | (f >> k)) & free1
                f_par = 1
            else:
                f = (f | (f >> 1) | (f << k) | (f >> k1)) & free0
                f_par = 0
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

        # Early 4-step pair + pocket stall check
        pf = f
        pb = b
        f = (f | (f << 1) | (f << k1) | (f >> k)) & free1
        b = (b | (b << 1) | (b << k1) | (b >> k)) & free1
        steps += 2
        if f & b:
            out.append(str(base + steps))
            continue
        f = (f | (f >> 1) | (f << k) | (f >> k1)) & free0
        b = (b | (b >> 1) | (b << k) | (b >> k1)) & free0
        steps += 2
        if f & b:
            out.append(str(base + steps))
            continue
        if f == pf or b == pb:
            out.append("-1")
            continue

        # Blind advance with periodic pocket stall check
        blind_quads = (manh - steps - 1) >> 2
        q_i = 0
        dead = False
        while q_i < blind_quads:
            pf = f
            pb = b
            f = (f | (f << 1) | (f << k1) | (f >> k)) & free1
            b = (b | (b << 1) | (b << k1) | (b >> k)) & free1
            f = (f | (f >> 1) | (f << k) | (f >> k1)) & free0
            b = (b | (b >> 1) | (b << k) | (b >> k1)) & free0
            steps += 4
            q_i += 1
            if (q_i & 3) == 0 and (f == pf or b == pb):
                dead = True
                break
        if dead:
            out.append("-1")
            continue

        # Adaptive bit-length-aware half-width bipartite BiBFS
        ans = -1
        pf = 0
        pb = 0
        chk_gap = 1
        cnt_chk = 0
        while True:
            fl = f.bit_length()
            bl = b.bit_length()
            if fl * 2 < bl:
                f = (f | (f << 1) | (f << k1) | (f >> k)) & free1
                f = (f | (f >> 1) | (f << k) | (f >> k1)) & free0
                steps += 2
                if f & b:
                    ans = steps
                    break
                f = (f | (f << 1) | (f << k1) | (f >> k)) & free1
                f = (f | (f >> 1) | (f << k) | (f >> k1)) & free0
                steps += 2
                if f & b:
                    ans = steps
                    break
                cnt_chk += 1
                if cnt_chk >= chk_gap:
                    if f == pf:
                        break
                    pf = f
                    cnt_chk = 0
                    if chk_gap < 8:
                        chk_gap <<= 1
            elif bl * 2 < fl:
                b = (b | (b << 1) | (b << k1) | (b >> k)) & free1
                b = (b | (b >> 1) | (b << k) | (b >> k1)) & free0
                steps += 2
                if f & b:
                    ans = steps
                    break
                b = (b | (b << 1) | (b << k1) | (b >> k)) & free1
                b = (b | (b >> 1) | (b << k) | (b >> k1)) & free0
                steps += 2
                if f & b:
                    ans = steps
                    break
                cnt_chk += 1
                if cnt_chk >= chk_gap:
                    if b == pb:
                        break
                    pb = b
                    cnt_chk = 0
                    if chk_gap < 8:
                        chk_gap <<= 1
            else:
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


def main() -> None:
    fname = listdir("/input")[0]
    stem = fname[:-3] if fname.endswith(".in") else fname
    with open("/input/" + fname, "rb") as fp:
        data = fp.read()
    res = solve_batch(data)
    with open("/output/" + stem + ".out", "wb") as fp:
        fp.write(res)


if __name__ == "__main__":
    main()
