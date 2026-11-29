#!/usr/bin/env python3
"""A small GPT that adds two-digit numbers, for week 11.

  python tools/gpt.py data [DIR]                          write the problems and the starting weights
  python tools/gpt.py train [--steps N] [--batch B]       print the training program
  python tools/gpt.py answer                              print the program that answers 100 problems
  python tools/gpt.py decode                              print the program that writes one answer token per call

A problem is nine tokens: two digits, +, two digits, = and the three digits of the sum, ones digit first.
"""
import sys, os, struct, random, hashlib, argparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'tests', 'week11', 'render', 'data')
V, T, D, H, F = 12, 8, 32, 2, 64
PLUS, EQ = 10, 11
N_TRAIN, N_HELD = 9000, 1000
LAYERS = [('emb', V, D), ('pos', T, D), ('wq', D, D), ('wk', D, D), ('wv', D, D), ('wo', D, D), ('wa', D, F), ('wb', F, D), ('wu', D, V)]
N_W = sum(a * b for _, a, b in LAYERS)

def problem(a, b):
  s = a + b
  return [a // 10, a % 10, PLUS, b // 10, b % 10, EQ, s % 10, s // 10 % 10, s // 100]

def problems():
  ps = [(a, b) for a in range(100) for b in range(100)]
  random.Random(411).shuffle(ps)
  return ps[:N_TRAIN], ps[N_TRAIN:]

def start_weights():
  r, out = random.Random(11), []
  for name, a, b in LAYERS:
    scale = {'emb': 0.1, 'pos': 0.02}.get(name, a ** -0.5)
    out += [r.gauss(0.0, scale) for _ in range(a * b)]
  return out

def write(d, name, fmt, xs):
  os.makedirs(d, exist_ok=True)
  open(os.path.join(d, name), 'wb').write(struct.pack(f'<{len(xs)}{fmt}', *xs))

def make_data(d):
  train, held = problems()
  write(d, 'add-train.i32', 'i', [t for p in train for t in problem(*p)])
  write(d, 'add-held.i32', 'i', [t for p in held for t in problem(*p)])
  write(d, 'gpt-start.f32', 'f', start_weights())

def sha(name): return hashlib.sha256(open(os.path.join(DATA, name), 'rb').read()).hexdigest()
def dims(*xs): return '[' + ' '.join(map(str, xs)) + ']'

class Prog:
  def __init__(self): self.lines, self.n, self.slots = [], {}, 0
  def let(self, name, rhs):
    k = self.n.get(name, 0); self.n[name] = k + 1
    ref = name if k == 0 else f'{name}_{k}'
    self.lines.append(f'%{ref:<7} = {rhs}'); return '%' + ref
  def buffer(self, name, n, dtype, extra=''):
    ref = self.let(name, f'buffer {n} {extra + " " if extra.startswith("[") else ""}dtype={dtype} slot={self.slots}' + (f' {extra}' if extra and not extra.startswith('[') else ''))
    self.slots += 1; return ref
  def url(self, name, n, dtype, f): return self.buffer(name, n, dtype, f'url=data/{f} sha256={sha(f)}')
  def reshape(self, name, x, *sh): return self.let(name, f'reshape {x} {dims(*sh)}')
  def permute(self, name, x, *p): return self.let(name, f'permute {x} {dims(*p)}')
  def expand(self, name, x, *sh): return self.let(name, f'expand {x} {dims(*sh)}')
  def stage(self, name, x): return self.let(name, f'stage {x}')
  def spread(self, name, x, frm, to): return self.expand(name, self.reshape(name + 'r', x, *frm), *to)
  def matmul(self, name, a, b): return self.stage(name, self.let(name + 'm', f'matmul {a} {b}'))
  def fold_last(self, name, x, n, op):
    p = self.permute(name + 'p', x, n - 1, *range(n - 1))
    return self.let(name, f'reduce {p} op={op} pop=1')
  def batch_matmul(self, name, a, b, n, p, q, r):
    ae = self.spread(name + 'a', a, (n, p, q, 1), (n, p, q, r))
    be = self.spread(name + 'b', b, (n, 1, q, r), (n, p, q, r))
    m = self.let(name + 'm', f'mul {ae} {be}')
    k = self.permute(name + 'k', m, 2, 0, 1, 3)
    return self.stage(name, self.let(name + 's', f'reduce {k} op=add pop=1'))
  def softmax(self, name, x, *sh):
    n, one = len(sh), sh[:-1] + (1,)
    top = self.let(name + 'd', 'detach ' + self.fold_last(name + 'x', x, n, 'max'))
    z = self.let(name + 'z', f'sub {x} ' + self.spread(name + 't', top, one, sh))
    e = self.stage(name + 'e', self.let(name + 'f', f'exp {z}'))
    s = self.stage(name + 's', self.fold_last(name + 'u', e, n, 'add'))
    return self.stage(name, self.let(name + 'q', f'fdiv {e} ' + self.spread(name + 'v', s, one, sh)))

def weights(p, flat):
  w, off = {}, 0
  for name, a, b in LAYERS:
    v = p.let(name + 'v', f'shrink {flat} {off} {dims(a * b)}')
    w[name] = p.reshape(name, v, a, b); off += a * b
  return w

def one_hot(p, name, ids, n, cls):
  q = p.let(name + 'q', 'cmpeq ' + p.spread(name + 'i', ids, (n, 1), (n, V)) + ' ' + p.spread(name + 'c', cls, (1, V), (n, V)))
  return p.let(name, f'cast {q} dtype=f32')

def forward(p, w, tokens, B, cls, mask, keep=None):
  x = p.matmul('xe', one_hot(p, 'oh', tokens, B * T, cls), w['emb'])
  x = p.stage('x', p.let('xp', 'add ' + p.reshape('xb', x, B, T, D) + ' ' + p.spread('ps', w['pos'], (1, T, D), (B, T, D))))
  flat = p.reshape('xf', x, B * T, D)
  def heads(name, m):
    y = p.reshape(name + 'h', p.matmul(name, flat, m), B, T, H, D // H)
    return p.reshape(name + 'f', p.permute(name + 'p', y, 0, 2, 1, 3), B * H, T, D // H)
  q, k, v = heads('q', w['wq']), heads('k', w['wk']), heads('v', w['wv'])
  s = p.batch_matmul('sc', q, p.permute('kt', k, 0, 2, 1), B * H, T, D // H, T)
  s = p.let('ss', f'mul {s} ' + p.expand('sd', f'{(D // H) ** -0.5!r}', B * H, T, T))
  s = p.let('sm', f'add {s} ' + p.spread('mk', mask, (1, T, T), (B * H, T, T)))
  a = p.softmax('at', s, B * H, T, T)
  y = p.batch_matmul('y', a, v, B * H, T, T, D // H)
  y = p.reshape('yf', p.permute('yp', p.reshape('yh', y, B, H, T, D // H), 0, 2, 1, 3), B * T, D)
  x = p.stage('x', p.let('xa', f'add {flat} ' + p.matmul('o', y, w['wo'])))
  z = p.let('z', 'relu ' + p.matmul('za', x, w['wa']))
  x = p.stage('x', p.let('xz', f'add {x} ' + p.matmul('zb', z, w['wb'])))
  x = p.let('xl', 'shrink ' + p.reshape('xs', x, B, T, D) + f' 0 5 0 {dims(B, 3, D)}')
  return p.matmul('lg', p.reshape('xt', x, B * 3, D), w['wu'])

def constants(p):
  cls = p.let('classes', 'load ' + p.buffer('cls', V, 'i32', dims(*range(V))))
  m = p.buffer('causal', T * T, 'f32', dims(*['0.0' if j <= i else '-1e9' for i in range(T) for j in range(T)]))
  return cls, p.reshape('mask', p.let('maskv', f'load {m}'), T, T)

def split(p, rows, B, tag):
  g = p.reshape('rows' + tag, rows, B, 9)
  ins = p.reshape('ids' + tag, p.let('inp' + tag, f'shrink {g} 0 0 {dims(B, T)}'), B * T)
  ans = p.reshape('want' + tag, p.let('out' + tag, f'shrink {g} 0 6 {dims(B, 3)}'), B * 3)
  return ins, ans

def count_right(p, logits, want, B, cls, tag):
  oh = one_hot(p, 'wo' + tag, want, B * 3, cls)
  best = p.fold_last('best' + tag, logits, 2, 'max')
  pick = p.fold_last('pick' + tag, p.let('got' + tag, f'mul {logits} {oh}'), 2, 'add')
  miss = p.let('miss' + tag, f'cmplt {pick} {best}')
  hit = p.let('hit' + tag, f'where {miss} ' + p.expand('zero' + tag, '0', B * 3) + ' ' + p.expand('one' + tag, '1', B * 3))
  r = p.permute('hp' + tag, p.reshape('hr' + tag, hit, B, 3), 1, 0)
  all3 = p.let('all' + tag, f'reduce {r} op=mul pop=1')
  return p.let('right' + tag, f'reduce {all3} op=add')

def store1(p, buf, x, tag):
  v = p.let(tag + 'w', f'shrink {buf} 0 []')
  return p.let(tag + '1', f'after {buf} ' + p.let(tag + 's', f'store {v} {x}'))

def train(steps, B):
  p = Prog()
  nb = N_TRAIN // B
  xs = p.url('prob', N_TRAIN * 9, 'i32', 'add-train.i32')
  w0 = p.url('w', N_W, 'f32', 'gpt-start.f32')
  m0, v0 = p.buffer('mom', N_W, 'f32'), p.buffer('var', N_W, 'f32')
  step = p.buffer('step', 1, 'i32'); pw = p.buffer('pows', 2, 'f32', '[1.0 1.0]')
  loss, right = p.buffer('loss', 1, 'f32'), p.buffer('right', 1, 'i32')
  cls, mask = constants(p)
  st = p.let('st', 'load ' + p.let('stv', f'shrink {step} 0 []'))
  off = p.let('off', 'mul ' + p.let('bi', f'mod {st} {nb}') + f' {B * 9}')
  rows = p.let('rows', 'load ' + p.let('rowv', f'shrink {xs} {off} {dims(B * 9)}'))
  ins, ans = split(p, rows, B, 't')
  flat = p.let('flat', f'load {w0}')
  lg = forward(p, weights(p, flat), ins, B, cls, mask)
  top = p.let('td', 'detach ' + p.fold_last('tm', lg, 2, 'max'))
  zs = p.let('lz', f'sub {lg} ' + p.spread('tt', top, (B * 3, 1), (B * 3, V)))
  es = p.let('le', f'exp {zs}')
  ls = p.let('ll', 'log ' + p.fold_last('ls', es, 2, 'add'))
  oh = one_hot(p, 'ot', ans, B * 3, cls)
  pk = p.fold_last('lk', p.let('lx', f'mul {zs} {oh}'), 2, 'add')
  nll = p.let('nl', f'sub {ls} {pk}')
  L = p.let('lv', 'mul ' + p.let('lt', f'reduce {nll} op=add') + f' {struct.unpack("<f", struct.pack("<f", 1 / (B * 3)))[0]!r}')
  g = p.stage('g', p.let('grad', f'gradient {L} {flat}'))
  def full(x): return p.expand('c', x, N_W)
  m = p.stage('m', p.let('ma', 'add ' + p.let('mb', 'mul ' + p.let('ml', f'load {m0}') + ' ' + full('0.9')) + ' ' + p.let('mg', f'mul {g} ' + full('0.1'))))
  gg = p.let('gg', f'mul {g} {g}')
  v = p.stage('vs', p.let('va', 'add ' + p.let('vb', 'mul ' + p.let('vl', f'load {v0}') + ' ' + full('0.99')) + ' ' + p.let('vg', f'mul {gg} ' + full('0.01'))))
  pl = p.let('pl', f'load {pw}')
  pn = p.stage('pn', p.let('pm', f'mul {pl} [0.9 0.99]'))
  c1 = p.let('c1', 'recip ' + p.let('c1a', 'sub 1.0 ' + p.let('c1b', f'index {pn} 0')))
  c2 = p.let('c2', 'recip ' + p.let('c2a', 'sub 1.0 ' + p.let('c2b', f'index {pn} 1')))
  sf = p.let('sf', f'cast {st} dtype=f32')
  lr = p.let('lr', 'mul ' + p.let('lf', 'sub 1.0 ' + p.let('lp', f'mul {sf} {1 / steps:.8f}')) + ' 0.01')
  mh = p.let('mh', f'mul {m} ' + p.expand('c1e', p.let('c1l', f'mul {c1} {lr}'), N_W))
  vh = p.let('vh', 'sqrt ' + p.let('vc', f'mul {v} ' + p.expand('c2e', c2, N_W)))
  up = p.let('up', f'fdiv {mh} ' + p.let('ve', f'add {vh} ' + full('1e-08')))
  nw = p.let('nw', f'sub {flat} {up}')
  for buf, x, tag in ((w0, nw, 'w'), (m0, m, 'mo'), (v0, v, 'vr'), (pw, pn, 'po')):
    p.let(tag + 'n', f'after {buf} ' + p.let(tag + 'st', f'store {buf} {x}'))
  store1(p, step, p.let('sn', f'add {st} 1'), 'sp')
  store1(p, loss, L, 'lo')
  store1(p, right, count_right(p, lg, ans, B, cls, 'r'), 'rg')
  return p.lines

def answer(B=100):
  p = Prog()
  xs = p.url('prob', N_HELD * 9, 'i32', 'add-held.i32')
  w0 = p.url('w', N_W, 'f32', 'gpt-trained.f32')
  right = p.buffer('right', 1, 'i32')
  step = p.buffer('step', 1, 'i32')
  cls, mask = constants(p)
  st = p.let('st', 'load ' + p.let('stv', f'shrink {step} 0 []'))
  off = p.let('off', 'mul ' + p.let('bi', f'mod {st} {N_HELD // B}') + f' {B * 9}')
  rows = p.let('rows', 'load ' + p.let('rowv', f'shrink {xs} {off} {dims(B * 9)}'))
  ins, ans = split(p, rows, B, 't')
  lg = forward(p, weights(p, p.let('flat', f'load {w0}')), ins, B, cls, mask)
  old = p.let('old', 'load ' + p.let('oldv', f'shrink {right} 0 []'))
  store1(p, right, p.let('tot', f'add {old} ' + count_right(p, lg, ans, B, cls, 'r')), 'rg')
  store1(p, step, p.let('sn', f'add {st} 1'), 'sp')
  return p.lines

def decode(a=47, b=85):
  p = Prog()
  w0 = p.url('w', N_W, 'f32', 'gpt-trained.f32')
  toks = p.buffer('toks', 9, 'i32', dims(*problem(a, b)[:6], 0, 0, 0))
  place = p.buffer('place', 1, 'i32')
  kc, vc = p.buffer('kcache', T * D, 'f32'), p.buffer('vcache', T * D, 'f32')
  cls = p.let('classes', 'load ' + p.buffer('cls', V, 'i32', dims(*range(V))))
  seats = p.let('seats', 'load ' + p.buffer('seat', T, 'i32', dims(*range(T))))
  w = weights(p, p.let('flat', f'load {w0}'))
  raw = p.let('raw', 'load ' + p.let('rawv', f'shrink {place} 0 []'))
  pos = p.let('at', f'mod {raw} {T}')
  tok = p.let('tok', 'load ' + p.let('tokv', f'shrink {toks} {pos} []'))
  oh = one_hot(p, 'oh', p.expand('tok1', tok, 1), 1, cls)
  seat = p.let('sq', f'cmpeq {seats} ' + p.expand('ate', pos, T))
  sh = p.reshape('sh', p.let('sc', f'cast {seat} dtype=f32'), 1, T)
  x = p.stage('x', p.let('xp', 'add ' + p.matmul('xe', oh, w['emb']) + ' ' + p.matmul('xs', sh, w['pos'])))
  row = p.let('row', f'mul {pos} {D}')
  def keep(buf, m, tag):
    y = p.reshape(tag + 'f', p.matmul(tag, x, w[m]), D)
    st = p.let(tag + 'st', 'store ' + p.let(tag + 'w', f'shrink {buf} {row} {dims(D)}') + f' {y}')
    z = p.reshape(tag + 'r', p.let(tag + 'l', 'load ' + p.let(tag + '1', f'after {buf} {st}')), T, H, D // H)
    return p.permute(tag + 'p', z, 1, 0, 2)
  k, v = keep(kc, 'wk', 'k'), keep(vc, 'wv', 'v')
  q = p.permute('qp', p.reshape('qr', p.matmul('q', x, w['wq']), 1, H, D // H), 1, 0, 2)
  s = p.batch_matmul('dot', q, p.permute('kt', k, 0, 2, 1), H, 1, D // H, T)
  s = p.let('ss', f'mul {s} ' + p.expand('sd', f'{(D // H) ** -0.5!r}', H, 1, T))
  late = p.let('late', 'cmplt ' + p.expand('atl', pos, T) + f' {seats}')
  mk = p.let('mk', f'where {late} ' + p.expand('no', '-1e9', T) + ' ' + p.expand('yes', '0.0', T))
  s = p.let('sm', f'add {s} ' + p.spread('mke', mk, (1, 1, T), (H, 1, T)))
  a = p.softmax('att', s, H, 1, T)
  y = p.batch_matmul('y', a, v, H, 1, T, D // H)
  y = p.reshape('yf', p.permute('yp', y, 1, 0, 2), 1, D)
  x = p.stage('x', p.let('xa', f'add {x} ' + p.matmul('o', y, w['wo'])))
  z = p.let('z', 'relu ' + p.matmul('za', x, w['wa']))
  x = p.stage('x', p.let('xz', f'add {x} ' + p.matmul('zb', z, w['wb'])))
  lg = p.reshape('lf', p.matmul('lg', x, w['wu']), V)
  best = p.stage('best', p.let('bm', f'reduce {lg} op=max'))
  less = p.let('less', f'cmplt {lg} ' + p.expand('be', best, V))
  ids = p.let('ids', f'where {less} ' + p.expand('zero', '0', V) + f' {cls}')
  pick = p.let('pick', f'reduce {ids} op=max')
  nv = p.let('nv', f'shrink {toks} ' + p.let('next', f'add {pos} 1') + ' []')
  new = p.let('new', 'where ' + p.let('early', f'cmplt {pos} 5') + ' ' + p.let('oldt', f'load {nv}') + f' {pick}')
  p.let('toks', f'after {toks} ' + p.let('ts', f'store {nv} {new}'))
  store1(p, place, p.let('pn', f'add {pos} 1'), 'pl')
  return p.lines

def main():
  ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
  ap.add_argument('what', choices=['data', 'train', 'answer', 'decode']); ap.add_argument('dir', nargs='?', default=DATA)
  ap.add_argument('--steps', type=int, default=400); ap.add_argument('--batch', type=int, default=64)
  a = ap.parse_args()
  if a.what == 'data': return make_data(a.dir)
  print('\n'.join(train(a.steps, a.batch) if a.what == 'train' else answer() if a.what == 'answer' else decode()))

if __name__ == '__main__': main()
