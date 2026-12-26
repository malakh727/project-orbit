#!/usr/bin/env bash
# Single entry point. Everything runs inside the container so results are reproducible.
#   ./run.sh build              build the image (Python 3.15, OpenSSL 3.5)
#   ./run.sh gate               feasibility gate: which algorithms and groups really work here
#   ./run.sh test [args]        unit and integration tests
#   ./run.sh demo [config]      live demo: session, measurements, attacks (classical | pqc | hybrid)
#   ./run.sh bench [--quick]    run the experiments, raw CSVs into results/raw/
#   ./run.sh trace              capture the packets of one session set-up per configuration
#   ./run.sh analyze            figures into results/figures/, tables into results/processed/summary.md
#   ./run.sh example            one record before encryption, on the wire and after decryption
#   ./run.sh shell              interactive shell in the container
#   ./run.sh <command>          run any command in the container
set -euo pipefail
cd "$(dirname "$0")"
IMAGE=project-orbit:latest
# NET_ADMIN is needed only for `tc netem`: delay and loss on the container's own loopback.
# It changes nothing on the host.
RUN=(docker run --rm -i --cap-add NET_ADMIN -v "$PWD":/work -w /work)
[ -t 0 ] && RUN+=(-t)
in_container() { "${RUN[@]}" "$IMAGE" "$@"; }

command="${1:-help}"
[ $# -gt 0 ] && shift
case "$command" in
  build)   docker build -t "$IMAGE" . ;;
  gate)    in_container python scripts/feasibility_gate.py ;;
  test)    in_container python -m pytest "$@" ;;
  demo)    in_container python -m orbit.demo "$@" ;;
  bench)   in_container python -m orbit.bench "$@" ;;
  trace)   in_container python scripts/trace_handshake.py "$@" ;;
  analyze) in_container python -m orbit.analysis "$@" ;;
  example) in_container python -m orbit.example "$@" ;;
  shell)   in_container bash ;;
  help)    sed -n '2,12p' "$0" ;;
  *)       in_container "$command" "$@" ;;
esac
