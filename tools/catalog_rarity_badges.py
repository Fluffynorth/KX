"""Website-only premium badge policy; never modifies rarity, value or card identity.

Visual threshold is SSR and above in each collectible checklist, with equivalent
premium TCG and Infinity Castle rarities chosen separately. See Kayou official
series checklists: Chapter Jin, Moon/Rainbow, Energy/Classic, Battlefield/Running
Heat, Roaming, Daily/Magic, and Infinity Castle. Unknown tiers stay obsidian.
"""
import re
from html import escape

GOLD = {
 'Naruto': 'SSR UR PTR HR PU MR BP AR SP SE CR XR ASP QR',
 'Demon Slayer': 'SP BP KR',
 'KPop Demon Hunters': 'SSR HR QR TR UR LR SP CR ZR BP SE',
 'Monster Jam': 'SSR UR LR AR MR CR ZR BP SE',
 'Tokidoki': 'SSR UR MR TR CR SP QR OR XR BP',
 'Winx Club': 'SSR HR TR UR UGR AR ZR CR BP SE',
 'My Little Pony': 'SSR UR UGR HR LSR SGR SC ZR TR TGR MTR USR XR SCR AR OR BP CR GR RR',
}
def rarity_label(rarity):
    return re.sub(r'^Diamond\s+', '\u25c7 ', str(rarity or ''), flags=re.I)
def badge_tone(collection, rarity):
    label = rarity_label(rarity).strip().upper()
    base = label.lstrip('\u25c7').strip()
    # Parallel normal cards remain lower tier. For MLP's TCG, printed star
    # variants are premium; the displayed original symbol remains intact.
    if collection == 'My Little Pony' and '\u203b' in base:
        return 'gold'
    return 'gold' if base in GOLD.get(collection,'').split() else 'obsidian'
def badge_html(collection, rarity):
    label=rarity_label(rarity)
    return '<span class="catalog-rarity-badge '+badge_tone(collection,rarity)+'">'+escape(label or 'Unknown',quote=True)+'</span>'
def title_html(name_html, collection, rarity):
    return '<div class="catalog-card-title"><strong>'+name_html+'</strong>'+badge_html(collection,rarity)+'</div>'
