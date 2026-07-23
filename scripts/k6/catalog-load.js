"""Script k6 — charge catalogue via Kong (mesures §10 rapport)."""

import http from "k6/http";
import { check, sleep } from "k6";

export const options = {
  stages: [
    { duration: "30s", target: 10 },
    { duration: "1m", target: 10 },
    { duration: "10s", target: 0 },
  ],
  thresholds: {
    http_req_duration: ["p(95)<500"],
    http_req_failed: ["rate<0.01"],
  },
};

const BASE = __ENV.BASE_URL || "http://localhost:8080";

export default function () {
  const res = http.get(`${BASE}/v1/catalog/plans`);
  check(res, {
    "status 200": (r) => r.status === 200,
    "has plans": (r) => JSON.parse(r.body).length > 0,
  });
  sleep(0.5);
}
