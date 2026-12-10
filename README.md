# oce-fullsend-repeat-773452

## Summarize job results

Run the standard-library CLI with a JSON file containing an array of job
records. Each record must have a non-empty `job` name and a `status` of
`passed` or `failed`:

```json
[
  {"job": "unit tests", "status": "passed"},
  {"job": "build", "status": "failed"}
]
```

```sh
python3 summarize_job_results.py results.json
```

The CLI prints `passed` and `failed` totals in that order. Empty arrays report
zero for both totals. Input files are limited to 1 MiB; invalid or oversized
input exits nonzero with a concise diagnostic that does not include job names.

Run the tests with the Python standard library:

```sh
python3 -m unittest discover -s tests
```
