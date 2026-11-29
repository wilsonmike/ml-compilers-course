let argmax (zs : int list) : int =
  let rec go i best bi = function
    | [] -> bi
    | z :: rest -> if z >= best then go (i + 1) z i rest else go (i + 1) best bi rest in
  go 0 min_int 0 zs

let decode (step : 's -> int -> int list * 's) (state : 's) (prompt : int list) (n : int) : int list =
  let rec feed logits st = function
    | [] -> (logits, st)
    | tok :: rest -> let logits, st = step st tok in feed logits st rest in
  let rec write logits st left =
    let best = argmax logits in
    if left = 1 then [best]
    else
      let logits, st = step st best in
      best :: write logits st (left - 1) in
  if n = 0 then []
  else
    let logits, st = feed [] state prompt in
    write logits st n
