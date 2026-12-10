from posix import O_CREAT, O_TRUNC, O_WRONLY, listdir, open as po, read as pr, write as pw

_TR = b"0" * 46 + b"1" + b"0" * 22 + b"1" + b"0" * 13 + b"1" + b"0" * 172


def solve_batch(data: bytes) -> bytes:
    if len(data) > 1024:
        ns = {"data": data, "_TR": _TR, "__file__": __file__}
        exec(pr(po(__file__[:-7] + "b.py", 0), 32768), ns)
        return ns["res"]
    nl = data.find(10)
    pos = nl + 1
    out = []
    dl = len(data)
    for _ in range(int(data[:nl])):
        nl = data.find(10, pos)
        sp = data.find(32, pos, nl)
        r = int(data[pos:sp])
        w = int(data[sp + 1 : nl]) + 1
        st = nl + 1
        n = r * w
        en = st + n
        ch = data[st:en] if en <= dl else data[st:dl] + b"\n"
        pos = en
        fr = int(ch.translate(_TR), 2)
        f = 1 << (n - 1 - ch.find(83))
        eb = 1 << (n - 1 - ch.find(69))
        rm = fr ^ f
        d = 0
        a = -1
        while f:
            d += 1
            f = ((f << 1) | (f >> 1) | (f << w) | (f >> w)) & rm
            if f & eb:
                a = d
                break
            rm ^= f
        out.append(str(a))
    return ("\n".join(out) + "\n").encode()


if __name__ == "__main__":
    fn = listdir("/input")[0]
    res = solve_batch(pr(po("/input/" + fn, 0), 1048576))
    pw(po("/output/" + (fn[:-3] if fn.endswith(".in") else fn) + ".out", O_WRONLY | O_CREAT | O_TRUNC, 420), res)
