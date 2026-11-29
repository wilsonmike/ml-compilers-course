let split_heads (xs : int list) (t : int) (h : int) (w : int) : int list =
  let x = Array.of_list xs in
  let out = ref [] in
  for a = 0 to h - 1 do
    for i = 0 to t - 1 do
      for e = 0 to w - 1 do
        out := x.(i * h * w + a * w + e) :: !out
      done
    done
  done;
  List.rev !out
