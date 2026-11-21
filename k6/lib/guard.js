// Approval gate. Runs in k6's init stage, before any request is sent: without a matching approval
// the script throws and k6 exits with zero traffic.
//
// A run is allowed when one of these holds:
//   1. BASE_URL points at this machine (localhost / 127.0.0.1): a self-hosted target needs no approval.
//   2. APPROVED_TARGET equals this script's target id AND APPROVAL_REF names the owner's written
//      approval (ticket or e-mail reference), e.g.
//      k6 run -e APPROVED_TARGET=ebay -e APPROVAL_REF="eBay ticket 12345" k6/ebay-load.js

const LOCAL_HOSTS = ['localhost', '127.0.0.1', '[::1]'];

export function hostOf(url) {
  const match = /^https?:\/\/([^/:]+|\[[^\]]+\])/i.exec(url);
  if (!match) throw new Error(`BASE_URL is not an http(s) URL: ${url}`);
  return match[1].toLowerCase();
}

export function isLocal(url) {
  return LOCAL_HOSTS.includes(hostOf(url));
}

export function requireApproval(target, baseUrl) {
  if (isLocal(baseUrl)) return 'local target (self-hosted, no approval needed)';
  const approvedTarget = (__ENV.APPROVED_TARGET || '').trim().toLowerCase();
  const ref = (__ENV.APPROVAL_REF || '').trim();
  if (approvedTarget !== target || ref.length < 3) {
    throw new Error(
      `REFUSED: ${target} at ${baseUrl} needs the owner's written approval before any load is sent.\n` +
        `Run with -e APPROVED_TARGET=${target} -e APPROVAL_REF="<ticket or e-mail reference>" ` +
        `only after that approval exists.`,
    );
  }
  return `approved: ${ref}`;
}
