/* LinkedIn logged-in jobs-search extractor.
 * Run via chrome-devtools `evaluate_script` on a page like:
 *   https://www.linkedin.com/jobs/search/?keywords=<q>&f_TPR=r172800&sortBy=DD
 * (f_TPR=r172800 = posted in last 48h; r86400 = 24h). Returns first-page cards.
 * DOM-based + best-effort — LinkedIn obfuscates/changes classes, so it queries
 * broadly off the /jobs/view/ anchors. JD text is NOT captured here (that needs
 * opening each card); use the detail-pane snippet in README for a single JD.
 */
() => {
  const out = [];
  const seen = new Set();
  document.querySelectorAll('a[href*="/jobs/view/"]').forEach((a) => {
    const m = a.href.match(/\/jobs\/view\/(\d+)/);
    if (!m) return;
    const id = m[1];
    if (seen.has(id)) return;
    seen.add(id);
    const card = a.closest('li') || a.closest('[class*="job-card"]') || a.parentElement;
    const pick = (sel) => {
      const e = card && card.querySelector(sel);
      return e ? e.innerText.trim().split('\n')[0] : '';
    };
    const title = (a.getAttribute('aria-label') || a.innerText || '').trim().split('\n')[0];
    const company =
      pick('.artdeco-entity-lockup__subtitle') ||
      pick('.job-card-container__primary-description') ||
      pick('[class*="subtitle"]');
    const location =
      pick('.job-card-container__metadata-item') || pick('[class*="metadata"]');
    if (title) {
      out.push({
        external_id: id,
        title,
        company,
        location,
        url: 'https://www.linkedin.com/jobs/view/' + id,
      });
    }
  });
  return out;
}
