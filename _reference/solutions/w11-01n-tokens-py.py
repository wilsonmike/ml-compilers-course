def encode(a: int, b: int) -> list[int]:
    s = a + b
    return [a // 10, a % 10, 10, b // 10, b % 10, 11, s % 10, s // 10 % 10, s // 100]
