def dot(q: list[float], k: list[float]) -> float:
    total = 0.0
    for a, b in zip(q, k):
        total += a * b
    return total

def scores(qs: list[list[float]], ks: list[list[float]], scale: float) -> list[list[float]]:
    table = []
    for i in range(len(qs)):
        row = []
        for j in range(len(ks)):
            row.append(dot(qs[i], ks[j]) * scale if j <= i else -1e9)
        table.append(row)
    return table
