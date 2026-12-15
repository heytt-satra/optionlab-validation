#!/usr/bin/env bash
set -euo pipefail
image=${1:?image digest or local tag required}
out=${2:?new output directory required}
repetitions=${3:-512}
seed=${4:-17}
[[ "$repetitions" =~ ^[0-9]+$ && "$seed" =~ ^[0-9]+$ ]]
mkdir "$out"
out=$(realpath "$out")
opts=(--rm --network none --read-only --tmpfs /tmp:rw,nosuid,nodev,size=64m
      --cap-drop ALL --security-opt no-new-privileges --pids-limit 128
      --user "$(id -u):$(id -g)" --mount "type=bind,src=$out,dst=/results")
docker run "${opts[@]}" "$image" price --kind call --spot 100 --strike 100 --years 1 --rate .05 --vol .2 --market 10.450583572185565 --method controlled --seed "$seed" > "$out/quote.json"
extra=()
if [[ "${5:-}" == "--smoke" ]]; then
  extra+=(--smoke)
fi
docker run "${opts[@]}" "$image" validate "${extra[@]}" --out /results/validation --repetitions "$repetitions" --seed "$seed"
docker run "${opts[@]}" "$image" verify /results/validation
printf '%s\n' "$image" > "$out/image.txt"
