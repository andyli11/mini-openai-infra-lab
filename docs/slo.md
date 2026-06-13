# Service Level Objectives

## Scope

This SLO applies to the local `mini-openai-infra-lab` API service.

This is a training SLO, not a production commitment.

## User journeys

The main user journeys are:

1. Check service health.
2. Check service readiness.
3. Create or update a user.
4. Fetch a user.
5. Create an event.

## Service Level Indicators

### Availability SLI

The percentage of valid non-debug HTTP requests that return a successful status code.

For this lab:

```text
good requests = HTTP 2xx or expected 4xx
bad requests = HTTP 5xx or timeout
availability = good requests / total requests
```

### Latency SLI

The percentage of valid non-debug HTTP requests that complete within the target
latency.

For this lab:

```text
request latency = time from receiving the request to sending the response
```

## Objectives

For the local Day 2 lab environment:

- Availability: 99% of valid non-debug requests should be successful during a load test.
- Latency: 95% of valid non-debug requests should complete in under 200 ms.
- Latency: 99% of valid non-debug requests should complete in under 500 ms.

These are training targets for a local Docker Compose environment, not production
commitments.

## Exclusions

The following do not count against the SLO:

- `/debug/*` endpoints.
- Invalid client requests that return expected `4xx` responses.
- Manual shutdowns, restarts, or local Docker daemon failures.
- First startup while the database is still becoming ready.

## Measurement

Day 2 measurement uses the k6 script in `loadtests/day2_baseline.js`.

The current load test checks:

- `PUT /users/{user_id}`
- `GET /users/{user_id}`
- `GET /readyz`
- Request ID propagation on load-tested requests.

The k6 thresholds should match the objectives above:

```text
http_req_failed rate < 1%
http_req_duration p95 < 200 ms
http_req_duration p99 < 500 ms
```

## Known Limitations

- This does not yet include a long-running measurement window.
- This does not yet measure every endpoint.
- This does not yet use a production metrics backend.
- Local machine load can distort results.
