from posix import open as po, read as pr


def _run(data: bytes, tr: bytes) -> bytes:
    nl = data.find(10)
    t = int(data[:nl])
    pos = nl + 1
    out = []
    int_fn = int
    dl = len(data)
    sfn = None
    scnt = 0

    for _ in range(t):
        nl = data.find(10, pos)
        sp = data.find(32, pos, nl)
        r = int_fn(data[pos:sp])
        c = int_fn(data[sp + 1 : nl])
        w = c + 1
        st = nl + 1
        n = r * w
        en = st + n
        ch = data[st:en] if en <= dl else data[st:dl] + b"\n"
        pos = en

        si = ch.find(83)
        ei = ch.find(69)
        if si - ei in (1, -1, w, -w):
            out.append("1")
            continue

        sr, sc = divmod(si, w)
        er, ec = divmod(ei, w)
        manh = abs(sr - er) + abs(sc - ec)

        if r >= 8 and c >= 15:
            b0 = ((r >> 1) & ~1) * w
            wp = 1 if (ch.find(35, b0, b0 + c) == -1 and ch.count(35, b0 + w, b0 + w + c) * 10 >= c * 8) else (
                0 if (ch.find(35, b0 + w, b0 + w + c) == -1 and ch.count(35, b0, b0 + c) * 10 >= c * 8) else -1
            )
            if wp != -1:
                scnt += 1
                if sfn is not None or scnt >= 2 or n >= 8000:
                    if sfn is None:
                        ns = {}
                        exec(pr(po(__file__[:-7] + "s.py", 0), 16384), ns)
                        sfn = ns["slotted"]
                    sa = sfn(lambda row: ch[row * w : row * w + c], r, sr, sc, er, ec, wp, tr)
                    if sa is not None:
                        out.append(str(sa))
                        continue
        if c >= 8 and r >= 15:
            mc = (c >> 1) & ~1
            wp = 1 if (ch[mc::w].find(35) == -1 and ch[mc + 1 :: w].count(35) * 10 >= r * 8) else (
                0 if (ch[mc + 1 :: w].find(35) == -1 and ch[mc::w].count(35) * 10 >= r * 8) else -1
            )
            if wp != -1:
                scnt += 1
                if sfn is not None or scnt >= 2 or n >= 8000:
                    if sfn is None:
                        ns = {}
                        exec(pr(po(__file__[:-7] + "s.py", 0), 16384), ns)
                        sfn = ns["slotted"]
                    sa = sfn(lambda col: ch[col::w], c, sc, sr, ec, er, wp, tr)
                    if sa is not None:
                        out.append(str(sa))
                        continue

        if sr + er < r:
            ch = ch[::-1]
            si = n - 1 - si
            ei = n - 1 - ei
            sr, sc = divmod(si, w)
            er, ec = divmod(ei, w)
            off = 1
        else:
            off = 0

        if (w & 1) == 0:
            ch = ch.replace(b"\n", b"##")
            w += 1
            si = sr * w + sc + off
            ei = er * w + ec + off
            n = r * w
        if n & 1:
            ch += b"#"
            n += 1
        hf = n >> 1
        k = w >> 1
        k1 = k + 1

        tc = ch.translate(tr)
        f0 = int_fn(tc[::2], 2)
        f1 = int_fn(tc[1::2], 2)

        sp_p = si & 1
        ep_p = ei & 1
        f = 1 << (hf - 1 - (si >> 1))
        b = 1 << (hf - 1 - (ei >> 1))

        steps = 0
        if sp_p != ep_p:
            if sp_p == 0:
                g = f | (f << k1)
                f = (g | (g >> k)) & f1
            else:
                g = f | (f << k)
                f = (g | (g >> k1)) & f0
            fp = 1 - sp_p
            steps = 1
            if not f:
                out.append("-1")
                continue
            if f & b:
                out.append("1")
                continue
        else:
            fp = sp_p

        if fp == 1:
            g = f | (f << k)
            f = (g | (g >> k1)) & f0
            g = b | (b << k)
            b = (g | (g >> k1)) & f0
            steps += 2
            if steps >= manh and (f & b):
                out.append(str(steps))
                continue
            if not f or not b:
                out.append("-1")
                continue

        ans = -1
        pf = f
        pb = b
        gap = 1
        cc = 0
        while True:
            g = f | (f << k1)
            f = (g | (g >> k)) & f1
            g = b | (b << k1)
            b = (g | (g >> k)) & f1
            steps += 2
            if steps >= manh and (f & b):
                ans = steps
                break
            g = f | (f << k)
            f = (g | (g >> k1)) & f0
            g = b | (b << k)
            b = (g | (g >> k1)) & f0
            steps += 2
            if steps >= manh and (f & b):
                ans = steps
                break
            cc += 1
            if cc >= gap:
                if f == pf or b == pb:
                    break
                pf = f
                pb = b
                cc = 0
                if gap < 8:
                    gap <<= 1

        out.append(str(ans))

    return ("\n".join(out) + "\n").encode()


res = _run(data, _TR)
