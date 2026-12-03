test_job_ids=()

cleanup_test_jobs() {
    local id
    for id in "${test_job_ids[@]}"; do
        if flux cancel "$id" >/dev/null 2>&1; then
            flux job wait-event -t 10 "$id" clean >/dev/null 2>&1 || true
        fi
    done
}

greedy_test_setup() {
    if [[ $(flux config get sched-fluxion-resource.match-policy) != greedy-cosched ]]; then
        printf 'Expected the greedy-cosched test instance\n' >&2
        return 1
    fi
    trap cleanup_test_jobs EXIT
}

submit_test_job() {
    local app=$1 ranks=$2 runtime=$3
    last_job_id=$(flux submit --job-name="$app" --requires="rank:$ranks" \
        -n 4 -c 1 -o cpu-affinity=off -t 5m sleep "$runtime")
    test_job_ids+=("$last_job_id")
}

submit_background() {
    local app=$1 rank=$2
    submit_test_job "$app" "$rank" 240
    flux job wait-event -t 15 "$last_job_id" start >/dev/null
}

submit_and_expect() {
    local app=$1 allowed_ranks=$2 expected_rank=$3 allocation

    submit_test_job "$app" "$allowed_ranks" 2
    flux job wait-event -t 15 "$last_job_id" alloc >/dev/null
    allocation=$(flux job info "$last_job_id" R | jq -c '.execution.R_lite')

    if ! jq -e --arg rank "$expected_rank" \
        'length > 0 and all(.[]; .rank == $rank)' <<< "$allocation" >/dev/null; then
        printf 'FAIL %s expected rank %s, got %s\n' \
            "$app" "$expected_rank" "$allocation" >&2
        return 1
    fi

    flux job wait-event -t 15 "$last_job_id" clean >/dev/null
    printf 'PASS %s chose rank %s %s\n' "$app" "$expected_rank" "$allocation"
}
