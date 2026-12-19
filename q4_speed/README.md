# Question 4: How much computing power does FPTA need?

## Method

xtrackr has a built-in speed test (`xtrackr bench`). It sends generated events to the software and counts the rows that PostgreSQL has saved to disk. It reports events per second, response times and memory use. The full description is in the xtrackr repository, file `docs/bench.md`.

We report three measurements:

| Measurement | What it shows |
|---|---|
| Events saved per second | How fast events reach the database with safe disk writes turned on |
| Events accepted per second over HTTP | How fast the web server takes in events before they are saved |
| Memory used by the server | How small a machine can run it |

## Status: pilot run only

The files in `results/2026-12-07-pilot/` come from one run on 7 December 2026.

- Machine: rented cloud server, 2 ARM cores (Neoverse-N1), 12 GB memory, Linux 6.8, PostgreSQL 18.6 on the same machine.
- Result: 53,023 events saved per second; 261,135 events accepted per second over HTTP with 50 events per request; server memory 4.3 MB idle.

This run is not good enough for the paper, for three reasons:

1. It is a single run, so there is no spread.
2. Other services were running on the machine.
3. It used xtrackr version `83aef72`, not the version in `XTRACKR_VERSION`.

## Run for the paper

On an idle Linux machine with Docker and the xtrackr binary built from the version in `XTRACKR_VERSION`:

```sh
make bench XTRACKR=/path/to/xtrackr
```

This runs each measurement 5 times and writes the files to `results/final/`. Expected run time: about 5 minutes.

## Limitations

- Generated events, not real shop traffic.
- One machine size.
- The database is on the same machine as the server.
