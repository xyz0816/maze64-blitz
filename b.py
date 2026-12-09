def solve(data: bytes, trans: bytes, load_mod) -> bytes:
    nl = data.find(10)
    t = int(data[:nl])
    pos = nl + 1
    out = []
    int_fn = int
    n_len = len(data)
    smod = None
    s_cnt = 0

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

        sr, sc = divmod(s_idx, w)
        er, ec = divmod(e_idx, w)

        # Cost-aware O(1) memchr probe for horizontal/vertical slotted serpentine mazes
        if r >= 8 and c >= 15:
            b0 = ((r >> 1) & ~1) * w
            wp = 1 if (chunk.find(35, b0, b0 + c) == -1 and chunk.count(35, b0 + w, b0 + w + c) * 10 >= c * 8) else (
                0 if (chunk.find(35, b0 + w, b0 + w + c) == -1 and chunk.count(35, b0, b0 + c) * 10 >= c * 8) else -1
            )
            if wp != -1:
                s_cnt += 1
                if smod is not None or s_cnt >= 2 or n >= 7000:
                    if smod is None:
                        smod = load_mod("s.py")
                    sa = smod["slotted"](lambda row: chunk[row * w : row * w + c], r, sr, sc, er, ec, wp, trans)
                    if sa is not None:
                        out.append(str(sa))
                        continue
        if c >= 8 and r >= 15:
            mc = (c >> 1) & ~1
            wp = 1 if (chunk[mc::w].find(35) == -1 and chunk[mc + 1 :: w].count(35) * 10 >= r * 8) else (
                0 if (chunk[mc + 1 :: w].find(35) == -1 and chunk[mc::w].count(35) * 10 >= r * 8) else -1
            )
            if wp != -1:
                s_cnt += 1
                if smod is not None or s_cnt >= 2 or n >= 7000:
                    if smod is None:
                        smod = load_mod("s.py")
                    sa = smod["slotted"](lambda col: chunk[col::w], c, sc, sr, ec, er, wp, trans)
                    if sa is not None:
                        out.append(str(sa))
                        continue

        # 180-deg flip when S and E sit in upper half -> keeps PyLong bitboards in low limbs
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

        tc = chunk.translate(trans)
        free0 = int_fn(tc[::2], 2)
        free1 = int_fn(tc[1::2], 2)

        sp_par = s_idx & 1
        ep_par = e_idx & 1
        f = 1 << (half - 1 - (s_idx >> 1))
        b = 1 << (half - 1 - (e_idx >> 1))

        steps = 0
        if sp_par != ep_par:
            if sp_par == 0:
                g = f | (f << k1)
                f = (g | (g >> k)) & free1
            else:
                g = f | (f << k)
                f = (g | (g >> k1)) & free0
            f_par = 1 - sp_par
            steps = 1
            if not f:
                out.append("-1")
                continue
            if f & b:
                out.append("1")
                continue
        else:
            f_par = sp_par

        if f_par == 1:
            g = f | (f << k)
            f = (g | (g >> k1)) & free0
            g = b | (b << k)
            b = (g | (g >> k1)) & free0
            steps += 2
            if f & b:
                out.append(str(steps))
                continue
            if not f or not b:
                out.append("-1")
                continue

        # Factorized 2-shift half-width bipartite BiBFS (5 PyLong ops/step, 100% C hotpath)
        ans = -1
        pf = f
        pb = b
        chk_gap = 1
        cnt_chk = 0
        while True:
            g = f | (f << k1)
            f = (g | (g >> k)) & free1
            g = b | (b << k1)
            b = (g | (g >> k)) & free1
            steps += 2
            if f & b:
                ans = steps
                break
            g = f | (f << k)
            f = (g | (g >> k1)) & free0
            g = b | (b << k)
            b = (g | (g >> k1)) & free0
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

        out.append(str(ans))

    return ("\n".join(out) + "\n").encode()
