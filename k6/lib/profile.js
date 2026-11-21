// Shared load profiles, pass criteria and the end-of-test report.
// Every number can be overridden with -e NAME=value so the approved figures can be matched exactly.

import { textSummary } from 'https://jslib.k6.io/k6-summary/0.1.0/index.js';

const num = (name, fallback) => {
  const v = __ENV[name];
  return v === undefined || v === '' ? fallback : Number(v);
};

export const PEAK_VUS = num('PEAK_VUS', 500);
export const MAX_RPS = num('MAX_RPS', 100); // hard cap on requests per second for the whole test
export const THINK_MIN_S = 1;
export const THINK_MAX_S = 3;

// Load test: ramp to PEAK_VUS, hold, ramp down.
export function loadStages() {
  return [
    { duration: __ENV.RAMP || '2m', target: PEAK_VUS },
    { duration: __ENV.HOLD || '5m', target: PEAK_VUS },
    { duration: '1m', target: 0 },
  ];
}

// Stress test: equal steps up to PEAK_VUS (default 50, 100, 200, 300, 400, 500), 30 s ramp + 2 min hold each.
export function stressStages() {
  const steps = (__ENV.STEPS || '50,100,200,300,400,500').split(',').map(Number);
  const stages = [];
  for (const users of steps) {
    stages.push({ duration: '30s', target: users }, { duration: __ENV.STEP_HOLD || '2m', target: users });
  }
  stages.push({ duration: '1m', target: 0 });
  return stages;
}

// Smoke: 1 user, 1 pass through the flow (still gated by the approval guard).
export const SMOKE = __ENV.SMOKE === '1';

export function options(stages) {
  if (SMOKE) {
    return { vus: 1, iterations: 1, thresholds: thresholds(false) };
  }
  return {
    scenarios: { main: { executor: 'ramping-vus', startVUs: 0, stages, gracefulRampDown: '30s' } },
    rps: MAX_RPS,
    thresholds: thresholds(true),
    // be identifiable to the site owner
    userAgent: `vv-course-loadtest/1.0 (${__ENV.APPROVAL_REF || 'local'})`,
  };
}

// Pass criteria: p95 < 2 s and < 1 % errors (same as the JMeter tests).
// Abort rule: stop when more than 10 % of requests fail, judged after a 30 s delay.
function thresholds(withAbort) {
  return {
    http_req_duration: ['p(95)<2000'],
    http_req_failed: withAbort
      ? ['rate<0.01', { threshold: 'rate<0.10', abortOnFail: true, delayAbortEval: '30s' }]
      : ['rate<0.01'],
    checks: ['rate>0.99'],
  };
}

export function think(sleepFn) {
  sleepFn(THINK_MIN_S + Math.random() * (THINK_MAX_S - THINK_MIN_S));
}

// Writes reports/k6-<name>-summary.json and .txt next to the console summary.
export function summary(name) {
  return (data) => ({
    stdout: textSummary(data, { indent: ' ', enableColors: true }),
    [`reports/k6-${name}-summary.json`]: JSON.stringify(data, null, 2),
    [`reports/k6-${name}-summary.txt`]: textSummary(data, { indent: ' ', enableColors: false }),
  });
}
