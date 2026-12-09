from posix import O_CREAT, O_RDONLY, O_TRUNC, O_WRONLY, close, listdir, open as p_open, read as p_read, write as p_write

_TRANS = (
    b"0000000000000000000000000000000000000000000000100000000000000000"
    b"0000010000000000000100000000000000000000000000000000000000000000"
    b"0000000000000000000000000000000000000000000000000000000000000000"
    b"0000000000000000000000000000000000000000000000000000000000000000"
)


def _load(name: str) -> dict:
    fd = p_open(__file__[:-7] + name, O_RDONLY)
    src = p_read(fd, 65536)
    close(fd)
    ns = {}
    exec(src, ns)
    return ns


def solve_batch(data: bytes) -> bytes:
    if len(data) > 2048:
        return _load("b.py")["solve"](data, _TRANS, _load)
    nl = data.find(10)
    t = int(data[:nl])
    pos = nl + 1
    out = []
    n_len = len(data)
    for _ in range(t):
        nl = data.find(10, pos)
        sp = data.find(32, pos, nl)
        r = int(data[pos:sp])
        w = int(data[sp + 1 : nl]) + 1
        start = nl + 1
        n = r * w
        end = start + n
        chunk = data[start:end] if end <= n_len else data[start:n_len] + b"\n"
        pos = end
        free = int(chunk.translate(_TRANS), 2)
        f = 1 << (n - 1 - chunk.find(83))
        eb = 1 << (n - 1 - chunk.find(69))
        rem = free ^ f
        steps = 0
        ans = -1
        while f:
            steps += 1
            f = ((f << 1) | (f >> 1) | (f << w) | (f >> w)) & rem
            if f & eb:
                ans = steps
                break
            rem ^= f
        out.append(str(ans))
    return ("\n".join(out) + "\n").encode()


if __name__ == "__main__":
    fn = listdir("/input")[0]
    fd = p_open("/input/" + fn, O_RDONLY)
    parts = []
    while True:
        buf = p_read(fd, 65536)
        if not buf:
            break
        parts.append(buf)
    close(fd)
    res = solve_batch(parts[0] if len(parts) == 1 else b"".join(parts))
    ofd = p_open("/output/" + (fn[:-3] if fn.endswith(".in") else fn) + ".out", O_WRONLY | O_CREAT | O_TRUNC, 0o644)
    p_write(ofd, res)
    close(ofd)
