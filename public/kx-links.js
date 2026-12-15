(() => {
  const path = location.pathname;
  const match = /^\/(store|listing|auction|profile|card|product)\/([1-9]\d{0,15})(?:\/([A-Za-z0-9_-][A-Za-z0-9._-]{0,99}|~(?:[a-f0-9]{4}){1,100}))?\/?$/.exec(path);
  if (!match || !Number.isSafeInteger(+match[2]) || (match[1] === 'product') !== !!match[3]) return;
  const panel = document.getElementById('kx-open-app');
  panel.querySelector('a').href = 'kayouexchange:/' + path.replace(/\/$/, '');
  panel.hidden = false;
})();
