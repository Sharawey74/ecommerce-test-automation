// ebay load test: up to PEAK_VUS (default 500) virtual users, 1-3 s think time, capped at MAX_RPS
// (default 100) requests/second. Refuses to start without the owner's written approval
// unless BASE_URL is local (see lib/guard.js and k6/README.md).
//
//   k6 run -e APPROVED_TARGET=ebay -e APPROVAL_REF="<reference>" k6/ebay-load.js

import { ebayBrowse } from './lib/flows.js';
import { requireApproval } from './lib/guard.js';
import { options as buildOptions, loadStages, summary } from './lib/profile.js';

const BASE_URL = (__ENV.BASE_URL || 'https://www.ebay.com').replace(/\/$/, '');
const APPROVAL = requireApproval('ebay', BASE_URL);

export const options = buildOptions(loadStages());

export function setup() {
  console.log(`ebay load against ${BASE_URL}: ${APPROVAL}`);
}

export default function () {
  ebayBrowse(BASE_URL);
}

export const handleSummary = summary('ebay-load');
