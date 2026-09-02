/* Wellfound (logged-in) jobs extractor — best-effort.
 * Wellfound sits behind DataDome, which frequently blocks automated browsers
 * even when logged in. If this returns [] (or the page shows a challenge),
 * that's DataDome — report it, don't retry aggressively.
 * Run via chrome-devtools `evaluate_script` on a wellfound.com jobs/search page.
 */
() => {
  const out = [];
  const seen = new Set();
  document.querySelectorAll('a[href*="/jobs/"]').forEach((a) => {
    const m = a.href.match(/\/jobs\/(\d+)(?:-|\/|$)/);
    if (!m) return;
    const id = m[1];
    if (seen.has(id)) return;
    seen.add(id);
    const card = a.closest('[data-test*="Job"]') || a.closest('div') || a.parentElement;
    const pick = (sel) => {
      const e = card && card.querySelector(sel);
      return e ? e.innerText.trim().split('\n')[0] : '';
    };
    const title = (a.innerText || a.getAttribute('title') || '').trim().split('\n')[0];
    const company =
      pick('[class*="company"]') || pick('a[href*="/company/"]') || pick('h2, h3');
    if (title) {
      out.push({ external_id: id, title, company, location: '', url: a.href });
    }
  });
  return out;
}
