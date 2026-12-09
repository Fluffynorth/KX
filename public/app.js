(() => {
  'use strict';
  const config = window.KAYOU_CONFIG || {};
  function getUrl(value) {
    if (!value || typeof value !== 'string') return null;
    try {
      const url = new URL(value, window.location.href);
      return url.protocol === 'https:' || (url.protocol === 'http:' && url.hostname === 'localhost') ? url.href : null;
    } catch { return null; }
  }
  function enableStore(id, value, label) {
    const url = getUrl(value);
    if (!url) return false;
    const link = document.getElementById(id);
    link.href = url;
    link.removeAttribute('aria-disabled');
    link.querySelector('small').textContent = label;
    return true;
  }
  const ios = enableStore('apple', config.appleUrl, 'Download on the');
  const android = enableStore('android', config.googlePlayUrl, 'Get it on');
  const status = document.getElementById('status');
  if (ios && android) status.hidden = true;
  else if (ios || android) status.textContent = ios ? 'Android coming soon.' : 'iOS coming soon.';
  for (const [id, value] of [['privacy', config.privacyUrl], ['terms', config.termsUrl]]) {
    const url = getUrl(value);
    if (url) {
      const link = document.getElementById(id);
      link.href = url;
      link.hidden = false;
    }
  }
  document.getElementById('year').textContent = new Date().getFullYear();
})();
