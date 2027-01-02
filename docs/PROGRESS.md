\# Progress

\- Done: services, load generator, logs, metrics, traces, alerts, incident API (steps 1-9)

\- Checked: stopping PostgreSQL opens one incident with error and latency alerts

\- Next: step 10, failure injector and ground truth


- Step 10: all six failures raised alerts. bad_config opened no incident in one run (cause unknown) and did on retry.

- Step 11: runner and scorer built. Dev runs on 2027-01-02: 8 of 8 detected in 50-55 s. The 2 missing-evidence dev runs were skipped.

- Step 12: five read-only tools and data snapshot, checked on a payment_down failure.

- Step 13: LangGraph agent works. First real investigation (payment stopped) was correct.

- Step 14: baseline added. Dev runs 2027-01-02: agent 6/8, baseline 6/8. Tuning runs, not final results.
