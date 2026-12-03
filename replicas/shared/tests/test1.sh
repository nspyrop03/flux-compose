source "${BASH_SOURCE[0]%/*}/helpers.sh"

greedy_test_setup

submit_background job-a 0
submit_background job-b 1

#                 app    allowed ranks  expected rank
submit_and_expect job-b   0-2            0
submit_and_expect job-c   0-2            1
submit_and_expect job-d   0-3            2