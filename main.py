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
        d = s - e
        if d == 1 or d == -1 or d == w or d == -w:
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


def _load_large():
    sfd = p_open(__file__[:-7] + "solver.py", O_RDONLY)
    parts = []
    while True:
        chunk = p_read(sfd, 65536)
        if not chunk:
            break
        parts.append(chunk)
    close(sfd)
    ns = {}
    exec(parts[0] if len(parts) == 1 else b"".join(parts), ns)
    return ns["solve_large"]


def solve_batch(data: bytes) -> bytes:
    if len(data) <= 2048:
        return _solve_small(data)
    return _load_large()(data, _TRANS)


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
    res = _solve_small(data) if len(data) <= 2048 else solve_batch(data)
    ofd = p_open("/output/" + stem + ".out", O_WRONLY | O_CREAT | O_TRUNC, 0o644)
    p_write(ofd, res)
    close(ofd)


if __name__ == "__main__":
    main()
