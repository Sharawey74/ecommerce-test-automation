// quickpizza stress test: up to PEAK_VUS (default 500) virtual users, 1-3 s think time, capped at MAX_RPS
// (default 100) requests/second. Refuses to start without the owner's written approval
// unless BASE_URL is local (see lib/guard.js and k6/README.md).
//
//   k6 run -e APPROVED_TARGET=quickpizza -e APPROVAL_REF="<reference>" k6/quickpizza-stress.js

import { quickpizzaBrowse } from './lib/flows.js';
import { requireApproval } from './lib/guard.js';
import { options as buildOptions, stressStages, summary } from './lib/profile.js';

const BASE_URL = (__ENV.BASE_URL || 'https://quickpizza.grafana.com').replace(/\/$/, '');
const APPROVAL = requireApproval('quickpizza', BASE_URL);

export const options = buildOptions(stressStages());

export function setup() {
  console.log(`quickpizza stress against ${BASE_URL}: ${APPROVAL}`);
}

export default function () {
  quickpizzaBrowse(BASE_URL);
}

export const handleSummary = summary('quickpizza-stress');
