// k6 is a modern load testing tool for testing the performance of your APIs and services. Its scripting API is JS based
import http from "k6/http";
// check validates responses and records the results in k6's metrics, while sleep simulates user think time between requests
import { check, sleep } from "k6";

// __ENV, __VU, and __ITER are special k6 global variables
const BASE_URL = __ENV.BASE_URL || "http://localhost:8000";

// load test configuration
export const options = {
  vus: 5,
  duration: "30s",
  thresholds: {
    http_req_failed: ["rate<0.01"],  // fail if more than 1% of requests fail
    http_req_duration: ["p(95)<200", "p(99)<500"],  // 95% under 200ms, 99% under 500ms
  },
};

// the default function is the entry point for each VU, and it will be executed in a loop for the duration of the test. Each VU will perform the same sequence of actions of creating a user, retrieving the user, and checking the service's readiness, while also validating the responses and recording metrics.
export default function () {
  const requestId = `k6-vu-${__VU}-iter-${__ITER}`;
  const userId = `load-user-${__VU}-${__ITER}`;
  const putRequestId = `${requestId}-put`;
  const getRequestId = `${requestId}-get`;
  const readyRequestId = `${requestId}-readyz`;

  // 1. PUT /users/{userId} to create or update a user
  const putUserResponse = http.put(
    `${BASE_URL}/users/${userId}`,
    JSON.stringify({  // stringify converts JS object to JSON string for the request body
      name: `Load User ${__VU}-${__ITER}`,
    }),
    {
      headers: {
        "Content-Type": "application/json",
        "X-Request-ID": putRequestId,
      },
    },
  );

  // check validates the response and records metrics
  check(putUserResponse, {
    "PUT /users status is 200": (response) => response.status === 200,
    "PUT /users echoes request id": (response) =>
      response.headers["X-Request-Id"] === putRequestId,
  });

  // 2. GET /users/{userId} to retrieve the user
  const getUserResponse = http.get(`${BASE_URL}/users/${userId}`, {
    headers: {
      "X-Request-ID": getRequestId,
    },
  });

  check(getUserResponse, {
    "GET /users status is 200": (response) => response.status === 200,
    "GET /users echoes request id": (response) =>
      response.headers["X-Request-Id"] === getRequestId,
    "GET /users returns matching id": (response) => response.json("id") === userId,
  });

  // 3. GET /readyz to check if the service is ready to receive traffic
  const readyResponse = http.get(`${BASE_URL}/readyz`, {
    headers: {
      "X-Request-ID": readyRequestId,
    },
  });

  check(readyResponse, {
    "GET /readyz status is 200": (response) => response.status === 200,
    "GET /readyz echoes request id": (response) =>
      response.headers["X-Request-Id"] === readyRequestId,
  });

  sleep(1);
}
