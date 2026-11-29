# .uir, week 11: running and training a real model (provisional)

Week 11 adds **no ops and no rules**. Everything in weeks 1 to 10 still holds. What changes is what you compile: a
small GPT, the kind of model behind a chat assistant, that learns to add two-digit numbers. The course schedule
calls this week "SOTA inference and training". The model, the programs and the one new test header below are our own design.

A compiler that finished week 10 should pass most of this suite as it stands. The tests that fail are the ones that
show you a bug the earlier weeks were too small to reach.

## 1. The kernel is called many times

So far the grader called your kernel once. Training takes hundreds of steps and writing an answer takes one call per
token, so from this week a test can ask for more:

* `# steps: N`: the grader fills every buffer from the program, calls your `kernel` `N` times in a row in one
  process, and then reads the buffers. N is at least 1.

Nothing about a single call changes. From the rules you already have, between calls:

* **Buffers keep what the last call left in them.** A buffer's data list or `url=` file is only its contents before
  the first call. Never print it into the kernel as constants.
* **An `alloc` starts at zero on every call**, and so does anything your compiler makes for itself: an accumulator
  for `reduce`, the memory behind a `stage`. A C array marked `static` is only zeroed once, when the program starts.
* **Every load reads the buffer as it is on this call.**

The result must be bit for bit what you get by running the program N times, each time starting from the buffers the
run before left behind. With `# render check:` only that threshold is tested, after the last call.

## 2. The task

A problem is 9 tokens: two digits, `+`, two digits, `=`, then the three digits of the sum, **ones digit first**.
`47 + 85 = 132` is `4 7 + 8 5 = 2 3 1`. Writing the ones first lets the model carry as it goes.

Tokens are i32: a digit is itself, `+` is 10 and `=` is 11, so the vocabulary has V = 12. The model reads T = 8
tokens, every one but the last. At each place it predicts the token that comes next. Only places 5, 6 and 7 matter:
they predict the three digits of the answer.

There are 10,000 problems. `add-train.i32` holds 9000 of them and `add-held.i32` the other 1000, which training never
sees. `tools/gpt.py data` writes both, from a fixed shuffle, along with the starting weights.

## 3. The model

Width D = 32, H = 2 heads, feed-forward width F = 64. The 9216 weights live in one buffer, in this order:

| name | shape | what it does |
|---|---|---|
| `emb` | `12×32` | one row per token |
| `pos` | `8×32` | one row per place |
| `wq`, `wk`, `wv` | `32×32` each | query, key and value |
| `wo` | `32×32` | mixes the heads back together |
| `wa`, `wb` | `32×64`, `64×32` | the feed-forward layer |
| `wu` | `32×12` | turns a place into 12 logits |

For a batch of B problems:

1. **Embed.** `x = onehot(tokens) @ emb`, plus the row of `pos` for each place. Shape `[B T D]`.
2. **Attention.** `q = x @ wq`, `k = x @ wk`, `v = x @ wv`, each split into heads of width D/H = 16 with a `reshape`
   and a `permute`, giving `[B·H T 16]`. Scores are `q @ kᵀ · 0.25`, plus a mask that is `0.0` where the column is not
   after the row and `-1e9` where it is. Softmax over the last axis, times `v`, heads merged, times `wo`. Added to `x`.
3. **Feed forward.** `x = x + relu(x @ wa) @ wb`.
4. **Logits.** Places 5 to 7 only: `x @ wu`, shape `[3B 12]`.

There are no biases and no normalization layers. The model has one layer, which is enough here.

**Softmax** subtracts the largest entry first, with that largest entry behind a `detach`. **Loss** is cross-entropy:
for each predicted place, `log(sum(exp(z))) - z[right token]`, where `z` is the logits minus their largest, averaged
over the `3B` places. `matmul` multiplies two matrices only, so a batch of matmuls is written with `reshape`,
`expand`, `mul`, `permute` and `reduce`, as in week 5.

## 4. Training

One call is one step of Adam on one batch of 64. The state is in buffers: the weights, a running mean (`mom`), a
running square (`var`), the powers of 0.9 and 0.99, and a step counter. A call:

1. picks batch `mod step 140` and loads its rows,
2. computes the loss and its `gradient` with respect to the whole weight buffer,
3. updates `mom = 0.9 · mom + 0.1 · g` and `var = 0.99 · var + 0.01 · g²`,
4. corrects both for having started at zero, dividing by `1 - 0.9^n` and `1 - 0.99^n` on call `n`,
5. subtracts `lr · mom / (sqrt(var) + 1e-8)`, where `lr` falls in a straight line from 0.01 to 0,
6. stores everything and adds 1 to the counter.

`tests/week11/render/gpt_train.uir` does 400 calls from random weights. It also stores how many of the batch's 64
sums the model got exactly right, before that step's update. The reference gets 64 on the last call. The test needs 60.

## 5. Inference

`gpt_answer.uir` loads trained weights and answers the 1000 held-out problems, 100 per call. A problem counts only if
all three digits are right, with the right earlier digits given as input. The reference gets 1000. The test needs 990.

`gpt_decode_*.uir` writes an answer the way a chat assistant does: one token per call, each read back in on the next
call. It keeps each place's key and value in a **cache**, so a call computes one row and not all eight. Calls 1 to 6 read the
prompt, and calls 6 to 8 each write a digit. These are checked bit for bit.

Offsets that come from a counter in memory, such as the batch and the cache row, need a `mod` so that bounds can prove
them safe (week 2).

## 6. Grading

`python tools/test.py --compiler YOURS --week 11`. Render tests keep their limits, with `# time:` and `# max_bytes:`
raised where the program is big. `python tools/gpt.py train` (or `answer`, or `decode`) prints the programs.
