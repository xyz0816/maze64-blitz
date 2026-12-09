def slotted(get_strip, dim: int, p0: int, q0: int, p1: int, q1: int, wp: int, trans: bytes) -> int | None:
    """Unified O(N) exact monotonic DP for horizontal and vertical slotted/serpentine mazes."""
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
