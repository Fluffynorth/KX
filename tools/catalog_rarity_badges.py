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
    label=rarity_label(rarity) or 'Unknown'
    tone=badge_tone(collection,rarity)
    return '<span class="catalog-rarity-badge '+tone+'"><img class="catalog-rarity-art" src="'+badge_path(tone,label)+'" alt="'+escape(label,quote=True)+'" width="'+str(badge_width(label))+'" height="21"></span>'
def title_html(name_html, collection, rarity):
    return '<div class="catalog-card-title"><strong>'+name_html+'</strong>'+badge_html(collection,rarity)+'</div>'

def badge_width(label):
    return max(26, 14+len(label)*7)
def badge_path(tone, label):
    return '/rarity-badges/'+tone+'-'+label.encode('utf-8').hex()+'.svg'
def badge_svg(tone,label):
    w=badge_width(label)
    if tone=='gold':
        gradient='<stop offset="0" stop-color="#8a632c"/><stop offset=".18" stop-color="#d2aa57"/><stop offset=".36" stop-color="#f5dfa6"/><stop offset=".49" stop-color="#edc97c"/><stop offset=".72" stop-color="#b28b4b"/><stop offset="1" stop-color="#e2bf7d"/>'
        line='#d2ad67';ink='#211608';texture='<rect x="1" y="1" width="'+str(w-2)+'" height="19" rx="4" fill="url(#grain)" opacity=".14"/>'
    else:
        gradient='<stop offset="0" stop-color="#2c2317"/><stop offset=".5" stop-color="#1b1712"/><stop offset="1" stop-color="#110f0d"/>'
        line='#8b6a39';ink='#e2c18a';texture=''
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="'+str(w)+'" height="21" viewBox="0 0 '+str(w)+' 21">'
            '<defs><linearGradient id="foil" x1="0" y1="0" x2="0" y2="1" gradientUnits="objectBoundingBox">'+gradient+'</linearGradient>'
            '<pattern id="grain" width="3" height="2" patternUnits="userSpaceOnUse"><path d="M0 .4H3" stroke="#fff" stroke-width=".4"/><path d="M0 1.4H3" stroke="#4b3215" stroke-width=".22"/></pattern></defs>'
            '<rect x=".5" y=".5" width="'+str(w-1)+'" height="20" rx="5" fill="url(#foil)" stroke="'+line+'"/>'
            +texture+'<text x="'+str(w/2)+'" y="14.2" text-anchor="middle" font-family="Arial,Helvetica,sans-serif" font-size="10.5" font-weight="700" fill="'+ink+'">'+escape(label)+'</text></svg>')
def write_assets(entries, public):
    directory=public/'rarity-badges'
    directory.mkdir(exist_ok=True)
    used={}
    for x in entries:
        label=rarity_label(x.get('rarity')) or 'Unknown'
        tone=badge_tone(x.get('collection'),x.get('rarity'))
        filename=badge_path(tone,label).rsplit('/',1)[1]
        used[filename]=badge_svg(tone,label)
    for filename,svg in used.items():
        (directory/filename).write_text(svg,encoding='utf-8')
    return len(used)
