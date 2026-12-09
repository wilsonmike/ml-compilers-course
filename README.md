# ML Compilers, From Zero

A free, open-source, self-paced course by Sharp Terminal. Take it at **[sharpterminal.com](https://sharpterminal.com)**.
You build a machine learning compiler from scratch, in Python or OCaml, inspired by the public syllabus
of [10-411, Compilers for Machine Learning](https://10-411.com/)
([technical syllabus](https://gist.github.com/geohot/4768597d9dc536446ee2d5de1f29e89d)).
**Independent. Not affiliated with CMU or George Hotz.**

The original course assumes strong C, a systems course and some GPU experience. This one adds a week 0 that teaches
those, and puts a diagram before every idea.

## Status: weeks 0 to 11

| week | topic | lessons | tests | spec |
|---|---|---|---|---|
| start | run a three-line program, then write the ten-line interpreter that runs it | 2 | exercises only | |
| learn | Python or OCaml from the start, and four hard ideas explained slowly | 6 + 6 + 4 | exercises only | |
| 0 | short primers, each read just before the week that needs it: C, memory, IRs, tensors, matmul, Python or OCaml setup | 7 | exercises only | |
| 1 | UOps and rewrites | 6 | 282 | [uir-week1.md](spec/uir-week1.md) |
| 2 | floats, memory and rendering C | 6 | 198 | [uir-week2.md](spec/uir-week2.md) |
| 3 | loops | 6 | 95 | [uir-week3.md](spec/uir-week3.md) |
| 4 | rangeify, reduce, materialization | 6 | 90 | [uir-week4.md](spec/uir-week4.md) |
| 5 | movement ops: reshape, permute, pad, shrink, any rank | 6 | 116 | [uir-week5.md](spec/uir-week5.md) |
| 6 | math ops, sugar, autodiff, data files, training on MNIST | 6 | 169 | [uir-week6.md](spec/uir-week6.md) |
| 7 | fast kernels: tiling, upcast, threads, speed tests | 6 | 41 | [uir-week7.md](spec/uir-week7.md) |
| 8 | GPUs: blocks and threads, shared memory, rendering CUDA | 6 | 42 | [uir-week8.md](spec/uir-week8.md) |
| 9 | GPUs, part 2: registers, fast GEMMs, tensor cores, convolutions, flash attention | 6 | 52 | [uir-week9.md](spec/uir-week9.md) |
| 10 | multiple GPUs: device loops, shards, moving memory, a sharded GEMM, training on several GPUs | 6 | 26 | [uir-week10.md](spec/uir-week10.md) |
| 11 | a real model: attention, loss, training a GPT from scratch, decoding with a cache | 6 | 48 | [uir-week11.md](spec/uir-week11.md) |
| end | a final project of your own | | | |

About 1,300 quizzes with hints and answers, 462 graded exercises (174 of them in Python) and 1159 compiler tests. `_reference/mutants.py` plants 299 plausible bugs in the reference compiler, one at a time, and each one must
make some test fail. One, per-thread memory kept in shared memory, gives the same answers and only fails a speed test on a real GPU, so the run lists it on its own line. With `--checks` it
also switches off each of the reference compiler's validations and simplifier rules, one at a time: most of these are caught, and the
rest are either backed up by a second check that rejects the same program or can't be reached by a valid one. Week 1 follows the official 10-411
[week 1 reference](https://10-411.com/assignments/week1.pdf): its format, semantics and outcomes. The format for weeks 2
to 11 is our own until the official one for each week is published, and then those specs and tests migrate.

## Taking the course

```
git clone https://github.com/wilsonmike/ml-compilers-course
cd ml-compilers-course
python tools/serve.py                       # the course and exercise runner at http://127.0.0.1:4111
```

Python 3.10 or newer, standard library only. From week 2 the grader also compiles the C your compiler prints, so it
needs `clang` or `gcc` on PATH. Weeks 8 to 10 run CUDA on a GPU if `nvcc` is there, and otherwise in an emulator built
with `clang++` or `g++`, so no GPU is needed.

You write your compiler in one of two languages, picked under Language in the sidebar: **Python** (the default) or
**OCaml**. Lesson 0.7 sets up a Python compiler project and covers the Python traps that matter here (i32 wrapping,
floor division, f32 rounding). The Learn OCaml lessons teach OCaml from scratch, and lesson 0.6 sets up an
OCaml compiler project and covers the OCaml traps that matter here. Exercises and the few instructions that differ
follow the track you pick.

Every lesson has LeetCode-style exercises in your language, C or .uir. Type in the editor (Vim, Emacs or Sublime
keys, picked under Keys in the sidebar). The same choice turns on keys for the whole site: move between parts and
lessons, jump to any link, and press `?` for the list. **Run** checks the examples and **Submit** runs the hidden tests, on your machine.
Python exercises need nothing extra. C needs `clang` or `gcc`, and OCaml exercises need `ocaml` on PATH. Without a
local OCaml you can use `--ocaml "docker run --rm -i ocaml/opam:alpine-ocaml-5.5 ocaml"`. The runner only listens on
127.0.0.1 and refuses requests from other sites.

The lessons also read fine on the hosted site or straight from disk. There the exercises show their examples, hints
and answers, and running code needs the local runner.

The hosted site counts visits with Google Analytics, along with lessons finished, quiz answers and exercises solved,
so we can see which lessons need work. Open any page with `?analytics=off` to turn that off in your browser
(`?analytics=on` turns it back on). The local server sends nothing.

## Grading your compiler

Write your compiler in any language, in its own repository. `templates/AGENTS.md` is a starting point if you use an
AI assistant and want it to explain rather than write your code.

```
python tools/test.py --compiler C:/path/to/your.exe --week 1        # grade your compiler
python tools/test.py --compiler C:/path/to/your.exe -k call -v      # one topic, with details
python tools/test.py --check-tests C:/path/to/your/tests/week1 --week 1   # check your own tests' file names
```

`--compiler` is anything the runner can start as `COMPILER FILE...`, and it prints one line per file: `MATCH FILE`,
`MISMATCH FILE`, `REJECTED FILE` or `OVERBUDGET FILE` (see [spec/uir-week1.md](spec/uir-week1.md)). Some tests also
run `COMPILER simplify FILE`, and from week 2 `COMPILER render FILE`. `python _reference/uirc.py --week=1 FILE...` prints
what the oracle says for your own files. `--compiler` can be a built OCaml executable such as
`_build/default/bin/main.exe`, or for a Python compiler the small wrapper script from lesson 0.7 (`mlc.cmd` on Windows,
an executable `compile` script on macOS and Linux).

## Layout

| path | what |
|---|---|
| `site/` | the lessons, quizzes and study resources. No build step, no dependencies. |
| `spec/` | the .uir format and semantics for each week |
| `tests/weekN/` | the compiler tests: `run` tests whose file name gives the expected outcome (`mismatch_`, `rejected_`, `overbudget_`, MATCH otherwise), `simplify` tests with a `# simplify:` header, and `render` tests from week 2 |
| `exercises/` | lesson exercises: starter code and tests (see `exercises/README.md`) |
| `tools/test.py` | the compiler test runner |
| `tools/serve.py` | the local course server and exercise runner |
| `tools/build_helpers.py`, `tools/build_static.py` | generate the test guides and the exercise data for the hosted site |
| `tools/check.py` | every check, in one command (below) |
| `site/vendor/codemirror/` | CodeMirror 5.65.16 (MIT), vendored so nothing loads from a CDN |
| `site/vendor/fonts/` | the Geist and Geist Mono fonts (SIL Open Font License, `OFL.txt`), served from the site itself |
| `_reference/` | **spoilers.** The reference compiler, the exercise answers, and the mutation harness. |

## Checking a change

```
python tools/check.py           # about a minute: everything below except the two slow ones, in parallel
python tools/check.py --full    # also the MNIST training test and the planted-bug run (about 6 minutes)
```

What it runs, and what each part protects:

| check | catches |
|---|---|
| `tools/design_lint.py` | design and copy rules: tints, small text, em dashes, semicolons in prose |
| `tools/check_site.py` | broken HTML, quiz keys that aren't an option, quizzes missing a hint or explanation, broken links, exercises without a solution, inline scripts that don't parse |
| `tools/check_spec_w6.py` | the week 6 spec's math definitions drifting from the reference |
| `tools/test.py --self-check --week N` | a test whose file name or header disagrees with the reference compiler |
| `_reference/check_exercises.py` | an exercise whose solution fails or whose starter already passes |
| `_reference/mutants.py` | tests too weak to notice a bug: it plants 299 plausible bugs into the reference, one at a time, and each must fail some test while an unmutated copy passes them all (5 minutes). `--checks` adds one bug per validation and simplifier rule. `--matrix` records every test each bug fails, for the test guides. |

The tricky values (f32 rounding and i32 wrapping) were also cross-checked against real C compiled with clang, and the week 6 gradients against finite differences. The week 8 and 9 CUDA tests, tensor cores and speed
tests included, were run on a real GPU (an RTX 4060 Ti, through `--cuda-docker`) as well as in the grader's emulator, which is
what `tools/check.py` uses.

## Contributing

Fixes to lessons, tests and specs are welcome. Run `python tools/check.py` before a pull request, and
`python tools/build_seo.py` if you added or renamed a page or changed `site/assets/course.css` or `course.js` (it stamps
their version into every page, so browsers can cache them for a year and still get each change).

## License

Code is MIT ([`LICENSE`](LICENSE)). The lessons and specs are CC BY-NC-SA 4.0. See
[`LICENSE-CONTENT.md`](LICENSE-CONTENT.md) for which is which.
