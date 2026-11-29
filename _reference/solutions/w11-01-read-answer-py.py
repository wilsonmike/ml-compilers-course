def pick(row: list[float]) -> int:
    best = 0
    for i in range(len(row)):
        if row[i] >= row[best]:
            best = i
    return best

def read_answer(rows: list[list[float]]) -> int:
    return pick(rows[0]) + 10 * pick(rows[1]) + 100 * pick(rows[2])
