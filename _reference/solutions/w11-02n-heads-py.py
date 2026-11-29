def split_heads(xs: list[int], t: int, h: int, w: int) -> list[int]:
    out = []
    for a in range(h):
        for i in range(t):
            for e in range(w):
                out.append(xs[i * h * w + a * w + e])
    return out
