import math

def loss_grad(z: list[float], right: int) -> list[float]:
    top = max(z)
    e = [math.exp(x - top) for x in z]
    s = sum(e)
    g = [x / s for x in e]
    g[right] = g[right] - 1.0
    return g
