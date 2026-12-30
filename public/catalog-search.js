(async () => {
  const q = document.querySelector('#query');
  const out = document.querySelector('#results');
  const status = document.querySelector('#result-status');
  const filters = document.querySelector('#filters');
  try {
    const data = await fetch('/catalog.json').then(r => {
      if (!r.ok) throw Error();
      return r.json();
    });
    // Disambiguate shared numbers using the complete catalog, not filtered results.
    const numberGroups = new Map();
    for (const x of data) {
      const key = JSON.stringify([x.collection || '', String(x.number || '').trim().toUpperCase()]);
      if (!numberGroups.has(key)) numberGroups.set(key, []);
      numberGroups.get(key).push(x);
    }
    const setLabels = new Map();
    for (const group of numberGroups.values()) {
      const bySeries = new Map();
      const identities = new Set();
      for (const x of group) {
        const series = String(x.series || ''), variant = String(x.variant || '');
        identities.add(JSON.stringify([series, variant]));
        if (!bySeries.has(series)) bySeries.set(series, new Set());
        bySeries.get(series).add(variant);
      }
      if (identities.size < 2) continue;
      for (const x of group) {
        const series = String(x.series || ''), variant = String(x.variant || '');
        const label = (series || 'Set not recorded') + (bySeries.get(series).size > 1 ? ' \u00b7 ' + (variant || 'Variant not recorded') : '');
        setLabels.set(x.url, label);
      }
    }

    // Keep the visual rarity policy in sync with tools/catalog_rarity_badges.py.
    const goldRarities = {"Naruto":["SSR","UR","PTR","HR","PU","MR","BP","AR","SP","SE","CR","XR","ASP","QR"],"Demon Slayer":["SP","BP","KR"],"KPop Demon Hunters":["SSR","HR","QR","TR","UR","LR","SP","CR","ZR","BP","SE"],"Monster Jam":["SSR","UR","LR","AR","MR","CR","ZR","BP","SE"],"Tokidoki":["SSR","UR","MR","TR","CR","SP","QR","OR","XR","BP"],"Winx Club":["SSR","HR","TR","UR","UGR","AR","ZR","CR","BP","SE"],"My Little Pony":["SSR","UR","UGR","HR","LSR","SGR","SC","ZR","TR","TGR","MTR","USR","XR","SCR","AR","OR","BP","CR","GR","RR"]};
    const rarityLabel = rarity => String(rarity || '').replace(/^Diamond\s+/i, '\u25c7 ');
    const rarityTone = (collection, rarity) => {
      const code = rarityLabel(rarity).trim().toUpperCase().replace(/^\u25c7+/, '').trim();
      if (collection === 'My Little Pony' && code.includes('\u203b')) return 'gold';
      return (goldRarities[collection] || []).includes(code) ? 'gold' : 'obsidian';
    };
    const params = new URLSearchParams(location.search);
    q.value = params.get('q') || '';
    let limit = 48;
    const controls = {};
    for (const [key, label, allLabel] of [
      ['collection', 'Collection', 'All collections'],
      ['rarity', 'Rarity', 'All rarities'],
      ['series', 'Series', 'All series'],
      ['language', 'Language', 'All languages']
    ]) {
      const l = document.createElement('label');
      const s = document.createElement('select');
      l.textContent = label;
      s.add(new Option(allLabel, ''));
      for (const v of [...new Set(data.map(x => x[key]).filter(Boolean))].sort()) {
        s.add(new Option(v, v));
      }
      s.value = params.get(key) || '';
      l.append(s);
      filters.append(l);
      controls[key] = s;
      s.onchange = () => { limit = 48; search(); };
    }
    const sortLabel = document.createElement('label');
    sortLabel.className = 'catalog-sort-button';
    sortLabel.innerHTML = '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 19V5M5 8l3-3 3 3M16 5v14m-3-3 3 3 3-3"/></svg><span class="catalog-sort-sr">Sort cards</span>';
    sortLabel.title = 'Sort cards';
    const sort = document.createElement('select');
    sort.add(new Option('Default order', ''));
    sort.add(new Option('Alphabetical: A–Z', 'name-asc'));
    sort.add(new Option('Alphabetical: Z–A', 'name-desc'));
    sort.add(new Option('Value: highest to lowest', 'value-desc'));
    sort.add(new Option('Value: lowest to highest', 'value-asc'));
    const requested = params.get('sort');
    sort.value = ['value-desc','value-asc','name-asc','name-desc'].includes(requested) ? requested : '';
    sort.setAttribute('aria-label','Sort cards');
    sortLabel.append(sort);
    const toolbar = document.createElement('div');
    toolbar.className = 'catalog-results-toolbar';
    status.before(toolbar);
    toolbar.append(status,sortLabel);
    const updateSortIcon = () => {
      sortLabel.dataset.active = sort.value ? 'true' : 'false';
      sortLabel.title = sort.options[sort.selectedIndex]?.text || 'Sort cards';
    };
    sort.onchange = () => { updateSortIcon(); limit = 48; search(); };
    updateSortIcon();
    const more = document.createElement('button');
    more.className = 'email-button';
    more.type = 'button';
    more.style.overflowAnchor = 'none';
    more.textContent = 'Show more cards';
    out.after(more);
    const priced = x => Number.isSafeInteger(x.market_value_cents) && x.market_value_cents > 0;
    const usd = new Intl.NumberFormat('en-US', {style:'currency',currency:'USD'});
    function search(appendOnly = false) {
      const term = q.value.trim().toLowerCase();
      const active = term || sort.value || Object.values(controls).some(s => s.value);
      if (!appendOnly) {
        out.replaceChildren();
        more.hidden = true;
      }
      document.querySelector('#browse').hidden = !!active;
      if (!active) {
        status.textContent = 'Choose a collection or search by character, card number or rarity.';
        return;
      }
      const relevance = (a,b) =>
        Number(b.number.toLowerCase() === term) - Number(a.number.toLowerCase() === term) ||
        Number([b.number,...(b.print_aliases || [])].some(v => v.toLowerCase() === term)) - Number([a.number,...(a.print_aliases || [])].some(v => v.toLowerCase() === term)) ||
        Number(b.name.toLowerCase().includes(term)) - Number(a.name.toLowerCase().includes(term));
      const matches = data.filter(x =>
        Object.entries(controls).every(([k,s]) => !s.value || x[k] === s.value) &&
        (!term || [x.name,x.number,x.collection,x.rarity,x.series,...(x.print_aliases || [])].some(v => String(v || '').toLowerCase().includes(term)))
      ).sort((a,b) => {
        if (sort.value === 'name-asc' || sort.value === 'name-desc') {
          const delta = a.name.localeCompare(b.name, undefined, {sensitivity:'base'});
          if (delta) return sort.value === 'name-asc' ? delta : -delta;
        }
        if (sort.value === 'value-asc' || sort.value === 'value-desc') {
          // Unknown prices follow real prices in either direction.
          const known = Number(priced(b)) - Number(priced(a));
          if (known) return known;
          if (priced(a) && priced(b)) {
            const delta = sort.value === 'value-asc' ?
              a.market_value_cents - b.market_value_cents :
              b.market_value_cents - a.market_value_cents;
            if (delta) return delta;
          }
        }
        return relevance(a,b);
      });
      status.textContent = matches.length.toLocaleString() + ' matches · showing ' + Math.min(limit,matches.length);
      more.hidden = matches.length <= limit;
      // Keep the existing DOM and loaded images when expanding the result grid.
      const start = appendOnly ? out.children.length : 0;
      for (const x of matches.slice(start,limit)) {
        const li = document.createElement('li');
        const a = document.createElement('a');
        const art = document.createElement('div');
        const name = document.createElement('strong');
        const meta = document.createElement('small');
        a.href = x.url;
        art.className = 'cardart';
        if (x.image) {
          const i = document.createElement('img');
          i.loading = 'lazy';
          i.referrerPolicy = 'no-referrer';
          i.alt = x.name + ' ' + x.number + ' ' + x.collection;
          i.src = x.image;
          art.append(i);
        } else art.textContent = 'Image unavailable';
        name.textContent = x.name || x.number;
        const title = document.createElement('div');
        title.className = 'catalog-card-title';
        const badge = document.createElement('span');
        const tone = rarityTone(x.collection, x.rarity);
        const label = rarityLabel(x.rarity) || 'Unknown';
        badge.className = 'catalog-rarity-badge ' + tone;
        const badgeArt = document.createElement('img');
        badgeArt.className = 'catalog-rarity-art';
        const labelHex = Array.from(new TextEncoder().encode(label), b => b.toString(16).padStart(2,'0')).join('');
        badgeArt.src = '/rarity-badges/' + tone + '-' + labelHex + (tone === 'gold' ? '-v2.png' : '.png');
        badgeArt.alt = label;
        badgeArt.width = Math.max(26,14+Array.from(label).length*7);
        badgeArt.height = 21;
        badge.append(badgeArt);
        title.append(name,badge);
        meta.textContent = x.number + (controls.collection.value ? '' : ' · ' + x.collection);
        a.append(art,title,meta);
        if (priced(x)) {
          const value = document.createElement('small');
          value.className = 'catalog-tile-value';
          value.textContent = usd.format(x.market_value_cents/100);
          a.append(value);
        }
        if (setLabels.has(x.url)) {
          const setLabel = document.createElement('small');
          setLabel.className = 'catalog-set-label';
          setLabel.textContent = setLabels.get(x.url);
          a.append(setLabel);
        }
        li.append(a);
        out.append(li);
      }
    }
    q.addEventListener('input',() => { limit=48;search(); });
    more.onclick = event => {
      const {scrollX, scrollY} = window;
      const firstNew = out.children.length;
      limit += 48;
      search(true);
      // Keyboard users can continue through the added cards without jumping.
      if (event.detail === 0) out.children[firstNew]?.querySelector('a')?.focus({preventScroll:true});
      window.scrollTo({left:scrollX,top:scrollY,behavior:'instant'});
    };
    search();
  } catch {
    status.textContent = 'Search unavailable. Browse collections below.';
  }
})();
