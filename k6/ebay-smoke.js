
import http from 'k6/http';
import { check, group, sleep } from 'k6';
import { requireApproval } from './lib/guard.js';

// --------------------------------------------------
// Configuration
// --------------------------------------------------

const BASE_URL = (
  __ENV.BASE_URL || 'https://www.ebay.com'
).replace(/\/+$/, '');

const SEARCH_TERM = (__ENV.SEARCH_TERM || 'laptop').trim();

const APPROVAL = requireApproval('ebay', BASE_URL);

// One virtual user, one iteration, three read-only page requests.
export const options = {
  vus: 1,
  iterations: 1,

  maxRedirects: 5,

  userAgent:
    'ecommerce-test-automation/1.0 (read-only smoke test)',

  thresholds: {
    http_req_failed: ['rate<0.01'],
    checks: ['rate>0.99'],
  },
};

// --------------------------------------------------
// Response diagnostics
// --------------------------------------------------

const CHALLENGE_PATTERN =
  /captcha|robot check|access denied|unusual traffic|automated access|verify.{0,30}(human|identity)/i;

function getHeader(res, headerName) {
  const entry = Object.entries(res.headers || {})
    .find(([name]) =>
      name.toLowerCase() === headerName.toLowerCase()
    );

  return entry ? entry[1] : '';
}

function inspectResponse(name, res, expectedText) {
  const body = String(res.body || '');
  const contentType = getHeader(res, 'content-type');

  const isHtml =
    /text\/html/i.test(contentType) ||
    /<!doctype html|<html[\s>]/i.test(body);

  const containsExpectedText =
    body.toLowerCase().includes(expectedText.toLowerCase());

  const challengeDetected =
    CHALLENGE_PATTERN.test(body);

  console.log(JSON.stringify({
    page: name,
    status: res.status,
    url: res.url,
    durationMs: res.timings.duration,
    contentType,
    bodyLength: body.length,
    containsExpectedText,
    challengeDetected,
    error: res.error || '',
    bodyPreview: body.slice(0, 250),
  }));

  check(res, {
    [`${name}: HTTP 200`]:
      (r) => r.status === 200,

    [`${name}: HTML response`]:
      () => isHtml,

    [`${name}: contains ${expectedText}`]:
      () => containsExpectedText,

    [`${name}: no detected access challenge`]:
      () => !challengeDetected,
  });
}

// --------------------------------------------------
// HTTP request helper
// --------------------------------------------------

function getPage(name, path, expectedText) {
  const response = http.get(
    `${BASE_URL}${path}`,
    {
      timeout: '20s',
      tags: {
        name: `GET ${name}`,
      },
      headers: {
        Accept:
          'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
      },
    }
  );

  inspectResponse(name, response, expectedText);

  return response;
}

// --------------------------------------------------
// Setup
// --------------------------------------------------

export function setup() {
  console.log(
    `eBay smoke test against ${BASE_URL}: ${APPROVAL}`
  );

  console.log(
    `Search term: ${SEARCH_TERM}`
  );
}

// --------------------------------------------------
// Main browsing workflow
// --------------------------------------------------

export default function () {
  group('eBay read-only smoke test', () => {

    // 1. Homepage
    getPage(
      'homepage',
      '/',
      'eBay'
    );

    sleep(1);

    // 2. Search results
    getPage(
      'search',
      `/sch/i.html?_nkw=${encodeURIComponent(SEARCH_TERM)}`,
      'results'
    );

    sleep(1);

    // 3. Electronics category
    getPage(
      'electronics',
      '/b/Electronics/bn_7000259124',
      'Electronics'
    );

  });
}
