let dot (q : float list) (k : float list) : float =
  List.fold_left2 (fun acc a b -> acc +. a *. b) 0.0 q k

let scores (qs : float list list) (ks : float list list) (scale : float) : float list list =
  List.mapi (fun i q -> List.mapi (fun j k -> if j <= i then dot q k *. scale else -1e9) ks) qs
