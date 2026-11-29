import math

def adam(w: float, grads: list[float], lr: float) -> float:
    mom = 0.0
    var = 0.0
    for n, g in enumerate(grads, start=1):
        mom = 0.9 * mom + 0.1 * g
        var = 0.99 * var + 0.01 * g * g
        m = mom / (1.0 - 0.9 ** n)
        v = var / (1.0 - 0.99 ** n)
        w = w - lr * m / (math.sqrt(v) + 1e-8)
    return w
