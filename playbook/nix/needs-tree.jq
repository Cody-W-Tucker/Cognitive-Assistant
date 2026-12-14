def indent($d): [range($d)] | map("  ") | join("");

(add // [])
| (sort_by(.name) | group_by(.name)
    | map(
        ([.[].partOf] | map(select(. != null)) | unique) as $ps
        | ([.[].experience] | unique) as $es
        | {
            name: .[0].name,
            experience: ($es | join(" / ") + if ($ps | length) > 1 then " [partOf differs: " + ($ps | join(", ")) + "]" else "" end),
            partOf: (if ($ps | length) == 0 then null elif ($ps | length) == 1 then $ps[0] else null end),
            roots: [.[] | .host as $h | .roots[] | "\($h): \(.)"]
          }
      )) as $needs
| ($needs | map({key: .name, value: .}) | from_entries) as $by
| def kids($s): [$needs[] | select(.partOf as $p | ($p != null and ($p | IN($s[])))) | .name | select(. as $c | ($c | IN($s[]) | not))];
  def close($seeds): ($seeds | until((kids(.) | length) == 0; . + kids(.)));
  def show($n; $d; $seen):
    if ($seen | index($n)) != null then
      indent($d) + "\($n): (cycle)"
    else
      $by[$n] as $x
      | (indent($d) + "\($x.name): \($x.experience)"),
        ($x.roots[] | indent($d + 1) + "- " + .),
        ($needs[] | select(.partOf == $n) | .name) as $c | show($c; $d + 1; $seen + [$n])
    end;
  if $top == "" then
    (([$needs[] | select(.partOf == null or $by[.partOf] == null) | .name]) as $tops
      | ([$needs[].name]) as $all
      | (close($tops)) as $reach
      | (($all - $reach) | map({n: ., s: (close([.]) | length)}) | sort_by(-.s) | map(.n)) as $rest
      | ((($tops[]) as $t | show($t; 0; [])),
        ((reduce ($rest[]) as $t
            ({done: $reach, lines: []};
              . as $st
              | if ($t | IN($st.done[])) then $st
                else ($st | .lines += [show($t; 0; [])] | .done += close([$t]))
                end)
          | .lines[]))))
  elif $by[$top] != null then
    show($top; 0; [])
  else
    "No need is named \($top). playbook-roots needs lists them all."
  end
