let pick (row : float list) : int =
  let rec go i best top = function
    | [] -> best
    | x :: rest -> if x >= top then go (i + 1) i x rest else go (i + 1) best top rest in
  go 0 0 neg_infinity row

let read_answer (rows : float list list) : int =
  List.fold_right (fun row acc -> pick row + 10 * acc) rows 0
