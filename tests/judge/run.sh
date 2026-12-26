#!/bin/bash
# Compares treelog with the go command's own code, on trees and notes made at random, whole and damaged, and on the recorded
# data of the example. DRIVER is the built tests/driver. Usage: tests/judge/run.sh [SEEDS]
set -euo pipefail
cd "$(dirname "$0")"
driver=$(realpath "${DRIVER:-../../bazel-bin/tests/driver/driver}")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
go build -o "$work/judge" .
for seed in $(seq "${1:-3}"); do
  echo "seed $seed"
  "$work/judge" cases ../../examples/go_sum/data "$seed" 200 > "$work/cases"
  "$driver" "$work/cases" > "$work/answers"
  "$work/judge" check "$work/cases" "$work/answers"
done
