"""Improve search discoverability without touching card identities, prices or artwork."""
from pathlib import Path
from collections import Counter, defaultdict
from urllib.parse import urlencode
from html import escape
import json, re, xml.etree.ElementTree as ET

P = Path(__file__).resolve().parents[1] / "public"
BASE = "https://kayouexchange.com"

def e(x): return escape(str(x), quote=True)

def replace_once(text, pattern, replacement):
    out, n = re.subn(pattern, lambda m: replacement, text, count=1, flags=re.S)
    if n != 1: raise ValueError(f"Missing expected markup: {pattern}")
    return out

def metadata(text, title, desc):
    text = replace_once(text, r"<title>.*?</title>", f"<title>{e(title)} | Kayou Exchange</title>")
    text = replace_once(text, r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{e(desc)}">')
    text = replace_once(text, r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{e(title)}">')
    return replace_once(text, r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{e(desc)}">')

def add_once(text, key, block, before):
    section = f"<!-- kx-seo:{key} -->{block}<!-- /kx-seo:{key} -->"
    pattern = rf"<!-- kx-seo:{key} -->.*?<!-- /kx-seo:{key} -->"
    if re.search(pattern,text,re.S): return replace_once(text, pattern, section)
    if before not in text: raise ValueError(f"No insertion point: {before}")
    return text.replace(before, section + before, 1)

def read(path): return path.read_text(encoding="utf-8")
def write(path, text):
    if path.is_file() and read(path) == text: return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as out: out.write(text)

def search_link(name, **kwargs):
    return "/cards/?" + e(urlencode({"collection": name, **kwargs}))

def apply(public=P):
    data = json.loads(read(public/"catalog.json"))
    groups = defaultdict(list)
    for row in data: groups[row["collection"]].append(row)
    plan = {}
    urls = {}
    for name, rows in sorted(groups.items()):
        path = rows[0]["url"].rsplit("/",2)[0] + "/"
        assert all(row["url"].startswith(path) for row in rows)
        urls[name] = path
        file = public/path.strip("/")/"index.html"
        old = read(file)
        sets = Counter(row.get("series") for row in rows if row.get("series"))
        title = f"{name} Kayou Card List & Values"
        desc = f"Browse {len(rows):,} {name} Kayou card entries: card images, numbers, rarities, set checklists and market values where available."
        updated = metadata(old,title,desc)
        hero = f'<div class="pagehero kx-seo-collection"><div class="kicker">COLLECTION / CARD LIBRARY</div><h1>{e(title)}</h1><p>{len(rows):,} catalog entries. Compare artwork, card numbers, rarities and available market values.</p><a class="email-button" href="{search_link(name)}">Search this collection</a><div class="kx-seo-links"><a href="{search_link(name,sort="value-desc")}">View card values</a><a href="/guides/digital-binder/">Digital binder guide</a></div>'
        if sets:
            hero += '<details class="kx-seo-sets"><summary>Browse by set</summary><ul>' + "".join(f'<li><a href="{search_link(name,series=s)}">{e(s)}</a> <small>({n:,})</small></li>' for s,n in sorted(sets.items())) + '</ul></details>'
        hero += '</div>'
        updated = replace_once(updated,r'<div class="pagehero[^"]*">.*?</div>(?=<ul class="cardlinks visualgrid collection-list">)',hero)
        assert old.split('<ul class="cardlinks visualgrid collection-list">',1)[1] == updated.split('<ul class="cardlinks visualgrid collection-list">',1)[1]
        plan[file] = updated
    linked = "".join(f'<li><a href="{e(path)}">{e(name)} Kayou card list</a> <span aria-hidden="true">·</span> <a href="{search_link(name,sort="value-desc")}">View values</a></li>' for name,path in urls.items())
    linked = '<ul class="kx-seo-franchises">' + linked + '</ul>'
    catalog = public/"cards/index.html"
    old = read(catalog)
    updated = metadata(old,"Kayou Card List, Database & Values","Search English-edition Kayou cards by character, card number, rarity or set. Compare available market values across all collections.")
    updated = replace_once(updated,r"<h1>.*?</h1>","<h1>Kayou Card List &amp; Database</h1>")
    updated = add_once(updated,"catalog-guides",'<div class="kx-seo-links"><a href="/guides/card-values/">Kayou card price guide</a><a href="/guides/digital-binder/">Kayou digital binder &amp; collection tracker</a></div>', '<section class="searchpanel">')
    plan[catalog] = updated
    guide = public/"guides/index.html"
    original = read(guide)
    updated = add_once(original,"guide-links",'<section class="webpanel"><h2>More collector guides</h2><div class="kx-seo-links"><a href="/guides/card-values/">Kayou card values and price guide</a><a href="/guides/digital-binder/">Kayou digital binder and collection tracker</a></div></section>', '</main>')
    plan[guide] = updated
    template = original
    def guide_page(slug, title, desc, body):
        path = "/guides/" + slug + "/"
        page = metadata(template,title,desc)
        page = page.replace(BASE+"/guides/\"",BASE+path+"\"")
        page = replace_once(page,r'<main class="webcontent">.*?</main>',f'<main class="webcontent">{body}</main>')
        plan[public/path.strip("/")/"index.html"] = page
        return BASE+path
    price_url = guide_page("card-values","Kayou Card Price Guide & Market Values",
        "Find Kayou card values by franchise, card number, rarity and set. Learn how to distinguish completed sales from reference estimates.",
        '<div class="pagehero"><div class="kicker">COLLECTOR GUIDE / CARD PRICES</div><h1>Kayou Card Price Guide &amp; Market Values</h1><p>Find the exact card before comparing prices. Our free public catalog includes available raw card market estimates, with no account needed.</p><a class="email-button" href="/cards/?sort=value-desc">Browse card values</a></div>'
        '<section class="webpanel"><h2>Find prices by collection</h2>'+linked+'</section>'
        '<section class="webpanel"><h2>How to value a Kayou card</h2><ol><li>Search its printed card number, name or set. Compare the image, language and variant, especially for cards that share artwork.</li><li>Open the individual card page. When an estimate is available, the price refers to a raw near-mint card; the price detail identifies the source and date.</li><li>Compare like with like: a graded slab, numbered variant, autograph or damaged copy may have a very different market value.</li></ol><p>Completed-sale data and reference estimates are not the same. A reference estimate is a guide, not evidence of a completed transaction. A missing value means there is not enough usable price information, not that the card is worthless.</p><p>Market prices change over time. An estimate does not guarantee what a buyer will pay.</p><a href="/guides/#rarity">Learn about Kayou card rarities</a></section>'
        '<section class="webpanel"><h2>Track a collection</h2><p>The upcoming Kayou Exchange mobile app includes personal binders and market insights for individual cards.</p><a href="/guides/digital-binder/">Learn about the digital binder</a></section>')
    binder_url = guide_page("digital-binder","Kayou Digital Binder & Card Collection Tracker",
        "Explore the Kayou Exchange digital card binder and collection tracker for iOS and Android. Browse free Kayou card checklists today; the mobile app is coming soon.",
        '<div class="pagehero"><div class="kicker">COLLECTOR GUIDE / MOBILE APP</div><h1>Kayou Digital Binder &amp; Card Collection Tracker</h1><p>A digital companion for collectors of Kayou trading cards. The public card catalog is available now; personal binders are part of the upcoming mobile app for iOS and Android.</p><a class="email-button" href="/#download">App launch information</a></div>'
        '<section class="webpanel"><h2>Organize your collection</h2><ul><li>Find cards by printed number, character, photo identification or collection.</li><li>Record copies and condition, keeping graded and raw cards separate.</li><li>Track acquisition costs and available market estimates for your collection.</li><li>Use the watchlist to keep an eye on marketplace items.</li></ul><p>The digital binder is collection-management software, not a physical storage binder. Personal inventories and marketplace features will be available in the mobile app, not the public website.</p></section>'
        '<section class="webpanel"><h2>Start with a free card checklist</h2>'+linked+'</section>'
        '<section class="webpanel"><h2>Know what your cards are worth</h2><p>Compare exact printings and available market values before buying or selling. We distinguish raw reference estimates from completed-sale data.</p><a href="/guides/card-values/">Explore the Kayou card price guide</a></section>')
    home = public/"index.html"
    old = read(home)
    updated = metadata(old,"Kayou Card Database, Card Lists & Collector App","Find Kayou card checklists, images, card numbers, rarities and market values across seven franchises. Digital binder and marketplace coming to iOS and Android.")
    updated = old if updated == old else updated
    updated = add_once(updated,"home-guides",'<div class="kx-seo-links"><a href="/guides/card-values/">Kayou card price guide</a><a href="/guides/digital-binder/">Kayou digital binder &amp; collection tracker</a></div>', '<div class="guidegrid">')
    plan[home] = updated
    sitemap=public/"sitemap.xml"
    old=read(sitemap)
    root=ET.fromstring(old)
    existing={entry.text for entry in root.findall("{*}url/{*}loc")}
    additions="".join(f"<url><loc>{e(u)}</loc></url>" for u in (price_url,binder_url) if u not in existing)
    plan[sitemap]=old.replace("</urlset>", additions+"</urlset>")
    css=public/"styles.css"
    old=read(css)
    fragment='\n/* kx-seo: compact discovery controls */\n.kx-seo-collection h1{font-size:clamp(27px,4vw,46px);margin:14px 0 12px}.kx-seo-links{display:flex;flex-wrap:wrap;gap:8px 18px;margin:12px 0;font-size:14px}.kx-seo-sets{margin:8px 0 0;font-size:14px}.kx-seo-sets summary{cursor:pointer;color:var(--ink);font-weight:650}.kx-seo-sets ul,.kx-seo-franchises{padding-left:20px;line-height:1.85}.kx-seo-sets ul{columns:2}.kx-seo-franchises li{margin:5px 0}.webpanel+.webpanel{margin-top:16px}@media(max-width:540px){.kx-seo-sets ul{columns:1}.kx-seo-links{gap:8px 14px}}\n'
    plan[css]=old if "/* kx-seo: compact discovery controls */" in old else old+fragment
    for file,text in plan.items(): write(file,text)
    print(f"PASS: {len(data):,} catalog entries preserved; {len(groups)} collection landing pages, two guides and sitemap updated.")
if __name__ == "__main__":
    apply()
    if (P/"sets/index.html").is_file():
        from extend_discovery import apply as extended
        extended(P)
