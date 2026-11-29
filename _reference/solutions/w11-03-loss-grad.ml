let loss_grad (z : float array) (right : int) : float array =
  let top = Array.fold_left max z.(0) z in
  let e = Array.map (fun x -> exp (x -. top)) z in
  let s = Array.fold_left (+.) 0.0 e in
  let g = Array.map (fun x -> x /. s) e in
  g.(right) <- g.(right) -. 1.0;
  g
