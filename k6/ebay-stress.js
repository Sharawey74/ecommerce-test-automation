// ebay stress test: up to PEAK_VUS (default 500) virtual users, 1-3 s think time, capped at MAX_RPS
// (default 100) requests/second. Refuses to start without the owner's written approval
// unless BASE_URL is local (see lib/guard.js and k6/README.md).
//
//   k6 run -e APPROVED_TARGET=ebay -e APPROVAL_REF="<reference>" k6/ebay-stress.js

import { ebayBrowse } from './lib/flows.js';
import { requireApproval } from './lib/guard.js';
import { options as buildOptions, stressStages, summary } from './lib/profile.js';

const BASE_URL = (__ENV.BASE_URL || 'https://www.ebay.com').replace(/\/$/, '');
const APPROVAL = requireApproval('ebay', BASE_URL);

export const options = buildOptions(stressStages());

export function setup() {
  console.log(`ebay stress against ${BASE_URL}: ${APPROVAL}`);
}

export default function () {
  ebayBrowse(BASE_URL);
}

export const handleSummary = summary('ebay-stress');
