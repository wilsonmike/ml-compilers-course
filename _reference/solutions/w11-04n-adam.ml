let adam (w : float) (grads : float list) (lr : float) : float =
  let w = ref w and mom = ref 0.0 and var = ref 0.0 in
  List.iteri (fun i g ->
    let n = float_of_int (i + 1) in
    mom := 0.9 *. !mom +. 0.1 *. g;
    var := 0.99 *. !var +. 0.01 *. g *. g;
    let m = !mom /. (1.0 -. 0.9 ** n) in
    let v = !var /. (1.0 -. 0.99 ** n) in
    w := !w -. lr *. m /. (sqrt v +. 1e-8)) grads;
  !w
