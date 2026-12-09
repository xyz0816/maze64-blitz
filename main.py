from posix import listdir

_TRANS = bytearray(b"0" * 256)
_TRANS[46] = 49  # '.'
_TRANS[83] = 49  # 'S'
_TRANS[69] = 49  # 'E'
_TRANS_BYTES = bytes(_TRANS)
_WALL16 = b"#" * 16
_DOT16 = b"." * 16


def _peel(chunk: bytes, r: int, w: int, start: int, target: int) -> tuple[int, int, int]:
    """Peel a forced (degree-1 start, degree-2 corridor) path using 16-byte jumps."""
    n = r * w
    cur = start
    nxt = -1
    cnt = 0
    if chunk[cur + 1] != 35 and chunk[cur + 1] != 10:
        nxt = cur + 1
        cnt += 1
    if cur > 0 and chunk[cur - 1] != 35 and chunk[cur - 1] != 10:
        nxt = cur - 1
        cnt += 1
    if cur + w < n and chunk[cur + w] != 35:
        nxt = cur + w
        cnt += 1
    if cur >= w and chunk[cur - w] != 35:
        nxt = cur - w
        cnt += 1
    if cnt == 0:
        return cur, 0, -1
    if cnt > 1:
        return cur, 0, 0

    wall16 = _WALL16
    dot16 = _DOT16
    row_limit_dn = n - w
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


def _greedy_manh(chunk: bytes, w: int, s_idx: int, e_idx: int, sr: int, sc: int, er: int, ec: int) -> int:
    """Fast Manhattan-optimal path check using C-speed horizontal wall scans."""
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

    # Attempt 1: S -> E, horizontal jump first
    p = s_idx
    rc = dc_abs
    rr = dr_abs
    while rc or rr:
        if rc:
            if dc == 1:
                wall = chunk.find(35, p + 1, p + rc + 1)
                if wall == -1:
                    p += rc
                    rc = 0
                    continue
                if wall > p + 1:
                    adv = wall - p - 1
                    p += adv
                    rc -= adv
                    continue
            else:
                wall = chunk.rfind(35, p - rc, p)
                if wall == -1:
                    p -= rc
                    rc = 0
                    continue
                if wall < p - 1:
                    adv = p - wall - 1
                    p -= adv
                    rc -= adv
                    continue
        if rr and chunk[p + dr] != 35:
            p += dr
            rr -= 1
        else:
            break
    else:
        return manh

    # Attempt 2: S -> E, vertical first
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
        return manh

    return 0


def solve_batch(data: bytes) -> bytes:
    nl = data.find(10)
    t = int(data[:nl])
    pos = nl + 1
    out = []
    trans = _TRANS_BYTES
    int_fn = int
    data_len = len(data)
    peel = _peel
    greedy = _greedy_manh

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

        s_idx, ds, st_s = peel(chunk, r, w, s_idx, e_idx)
        if st_s == 1:
            out.append(str(ds))
            continue
        if st_s == -1:
            out.append("-1")
            continue

        e_idx, de, st_e = peel(chunk, r, w, e_idx, s_idx)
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
        g = greedy(chunk, w, s_idx, e_idx, sr, sc, er, ec)
        if g:
            out.append(str(base + g))
            continue

        manh = abs(sr - er) + abs(sc - ec)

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

        # Blind advance while steps + 4 <= manh - 1 (impossible to meet earlier)
        blind_quads = (manh - steps - 1) >> 2
        for _ in range(blind_quads):
            f = (f | (f << 1) | (f << k1) | (f >> k)) & free1
            b = (b | (b << 1) | (b << k1) | (b >> k)) & free1
            f = (f | (f >> 1) | (f << k) | (f >> k1)) & free0
            b = (b | (b >> 1) | (b << k) | (b >> k1)) & free0
            steps += 4

        ans = -1
        pf = 0
        pb = 0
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
