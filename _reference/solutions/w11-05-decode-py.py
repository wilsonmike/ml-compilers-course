def decode(step, state, prompt, n):
    out = []
    if n == 0:
        return out
    for tok in prompt:
        logits, state = step(state, tok)
    while True:
        best = 0
        for i in range(len(logits)):
            if logits[i] >= logits[best]:
                best = i
        out.append(best)
        if len(out) == n:
            return out
        logits, state = step(state, best)
