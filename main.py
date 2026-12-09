from posix import O_CREAT, O_RDONLY, O_TRUNC, O_WRONLY, close, listdir, open as p_open, read as p_read, write as p_write

_T = bytearray(b"0" * 256)
_T[46] = _T[83] = _T[69] = 49
_TRANS = bytes(_T)


def _solve_small(data: bytes) -> bytes:
    nl = data.find(10)
    t = int(data[:nl])
    pos = nl + 1
    out = []
    trans = _TRANS
    n_len = len(data)
    for _ in range(t):
        nl = data.find(10, pos)
        sp = data.find(32, pos, nl)
        r = int(data[pos:sp])
        c = int(data[sp + 1 : nl])
        w = c + 1
        start = nl + 1
        n = r * w
        end = start + n
        chunk = data[start:end] if end <= n_len else data[start:n_len] + b"\n"
        pos = end
        s = chunk.find(83)
        e = chunk.find(69)
        if s - e in (1, -1, w, -w):
            out.append("1")
            continue
        free = int(chunk.translate(trans), 2)
        f = 1 << (n - 1 - s)
        b = 1 << (n - 1 - e)
        rem = free ^ f ^ b
        steps = 0
        ans = -1
        while True:
            steps += 1
            nxt = (f << 1) | (f >> 1) | (f << w) | (f >> w)
            if nxt & b:
                ans = steps
                break
            f = nxt & rem
            if not f:
                break
            rem ^= f
            steps += 1
            nxt = (b << 1) | (b >> 1) | (b << w) | (b >> w)
            if nxt & f:
                ans = steps
                break
            b = nxt & rem
            if not b:
                break
            rem ^= b
        out.append(str(ans))
    return ("\n".join(out) + "\n").encode()


def _load(name: str) -> dict:
    fd = p_open(__file__[:-7] + name, O_RDONLY)
    src = p_read(fd, 65536)
    close(fd)
    ns = {}
    exec(src, ns)
    return ns


def solve_batch(data: bytes) -> bytes:
    if len(data) <= 2048:
        return _solve_small(data)
    return _load("core.py")["solve_large"](data, _TRANS, _load)


def main() -> None:
    fname = listdir("/input")[0]
    stem = fname[:-3] if fname.endswith(".in") else fname
    fd = p_open("/input/" + fname, O_RDONLY)
    chunks = []
    while True:
        buf = p_read(fd, 65536)
        if not buf:
            break
        chunks.append(buf)
    close(fd)
    data = chunks[0] if len(chunks) == 1 else b"".join(chunks)
    res = solve_batch(data)
    ofd = p_open("/output/" + stem + ".out", O_WRONLY | O_CREAT | O_TRUNC, 0o644)
    p_write(ofd, res)
    close(ofd)


if __name__ == "__main__":
    main()
