"""Disambiguate repeated printed numbers, without cluttering unique cards."""
from collections import defaultdict
from html import escape

def labels_for(entries):
    groups = defaultdict(list)
    for entry in entries:
        groups[(entry.get('collection', ''), str(entry.get('number') or '').strip().upper())].append(entry)
    labels = {}
    for group in groups.values():
        identities = {(str(x.get('series') or ''), str(x.get('variant') or '')) for x in group}
        if len(identities) < 2:
            continue
        by_series = defaultdict(set)
        for series, variant in identities:
            by_series[series].add(variant)
        for x in group:
            series = str(x.get('series') or '')
            variant = str(x.get('variant') or '')
            label = series or 'Set not recorded'
            if len(by_series[series]) > 1:
                label += ' \u00b7 ' + (variant or 'Variant not recorded')
            labels[x['url']] = label
    return labels

def set_label_markup(label):
    return '<small class="catalog-set-label">'+escape(label, quote=True)+'</small>' if label else ''
