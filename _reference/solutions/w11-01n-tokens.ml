let encode (a : int) (b : int) : int list =
  let s = a + b in
  [a / 10; a mod 10; 10; b / 10; b mod 10; 11; s mod 10; s / 10 mod 10; s / 100]
