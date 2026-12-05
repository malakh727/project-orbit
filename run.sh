#!/usr/bin/env bash
# Single entry point. Everything runs inside the container so results are reproducible.
#   ./run.sh build         build the image
#   ./run.sh gate          feasibility gate: which algorithms/groups really work here
#   ./run.sh test          unit + integration tests
#   ./run.sh shell         interactive shell in the container
#   ./run.sh <anything>    run a command in the container, e.g. ./run.sh python -m orbit.demo
set -euo pipefail
cd "$(dirname "$0")"
IMAGE=project-orbit:latest
# NET_ADMIN is needed only for `tc netem` (delay/loss emulation on the container's own loopback).
RUN=(docker run --rm -i --cap-add NET_ADMIN -v "$PWD":/work -w /work)
[ -t 0 ] && RUN+=(-t)

case "${1:-help}" in
  build) docker build -t "$IMAGE" . ;;
  gate)  "${RUN[@]}" "$IMAGE" python scripts/feasibility_gate.py ;;
  test)  shift; "${RUN[@]}" "$IMAGE" python -m pytest "$@" ;;
  shell) "${RUN[@]}" "$IMAGE" bash ;;
  help)  sed -n '2,8p' "$0" ;;
  *)     "${RUN[@]}" "$IMAGE" "$@" ;;
esac
