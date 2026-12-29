(() => {
  const grid = document.querySelector('.collection-list');
  if (!grid) return;
  const cards = Array.from(grid.children).map((tile, index) => {
    const priceText = (tile.querySelector('.catalog-tile-value')?.textContent || '').trim();
    const valid = /^\$\d{1,3}(?:,\d{3})*(?:\.\d{2})$/.test(priceText) || /^\$\d+\.\d{2}$/.test(priceText);
    const cents = valid ? Math.round(Number(priceText.replace(/[$,]/g, '')) * 100) : null;
    return {tile,index,name:tile.querySelector('strong')?.textContent || '',
      value:Number.isSafeInteger(cents) && cents > 0 ? cents : null};
  });
  const bar = document.createElement('div');
  bar.className = 'catalog-results-toolbar collection-sortbar';
  const label = document.createElement('label');
  label.className = 'catalog-sort-button';
  label.innerHTML = '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 19V5M5 8l3-3 3 3M16 5v14m-3-3 3 3 3-3"/></svg><span class="catalog-sort-sr">Sort cards</span>';
  label.title = 'Sort cards';
  const select = document.createElement('select');
  for (const [value,text] of [
    ['','Default order'],['name-asc','Alphabetical: A–Z'],['name-desc','Alphabetical: Z–A'],
    ['value-desc','Value: highest to lowest'],['value-asc','Value: lowest to highest']
  ]) select.add(new Option(text,value));
  select.setAttribute('aria-label','Sort cards');
  label.append(select);
  bar.append(label);
  grid.before(bar);
  select.onchange = () => {
    const mode = select.value;
    label.dataset.active = mode ? 'true' : 'false';
    label.title = select.options[select.selectedIndex]?.text || 'Sort cards';
    const ordered = cards.slice().sort((a,b) => {
      if (mode === 'name-asc' || mode === 'name-desc') {
        const d = a.name.localeCompare(b.name, undefined, {sensitivity:'base'});
        if (d) return mode === 'name-asc' ? d : -d;
      }
      if (mode === 'value-asc' || mode === 'value-desc') {
        const known = Number(b.value !== null) - Number(a.value !== null);
        if (known) return known;
        if (a.value !== null && b.value !== null && a.value !== b.value)
          return mode === 'value-asc' ? a.value-b.value : b.value-a.value;
      }
      return a.index-b.index;
    });
    grid.replaceChildren(...ordered.map(x=>x.tile));
  };
  const requestedSort = new URLSearchParams(location.search).get("sort");
  if (["name-asc","name-desc","value-desc","value-asc"].includes(requestedSort)) { select.value=requestedSort; select.onchange(); }
})();
