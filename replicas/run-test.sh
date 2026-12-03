#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"

name=${1:-greedy-placement}
if [[ ! -f "shared/tests/$name.sh" ]]; then
    printf 'Test not found: %s\n' "$name" >&2
    exit 2
fi

docker compose -f docker-compose.yml -f compose.greedy-test.yml \
    exec -T --index 1 node bash -euo pipefail "/work/tests/$name.sh"