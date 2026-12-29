"""Restore compact collector-first presentation without changing SEO metadata, catalog or URLs."""
from pathlib import Path
from collections import defaultdict
import json,re
from improve_discovery import P,e,read,write,replace_once,search_link
from urllib.parse import urlencode

def strip_block(s,key):
    return re.sub(rf"<!-- kx-seo:{key} -->.*?<!-- /kx-seo:{key} -->","",s,flags=re.S)

def main(s,body):
    return replace_once(s,r'<main class="webcontent">.*?</main>',f'<main class="webcontent">{body}</main>')

def header(title,desc="",kicker="COLLECTOR GUIDE",back=True):
    return ('<a class="kx-small-back" href="/guides/">‹ All guides</a>' if back else '')+f'<div class="kx-clean-heading"><div class="kicker">{e(kicker)}</div><h1>{e(title)}</h1>'+ (f'<p>{e(desc)}</p>' if desc else '')+'</div>'

def article(title,desc,content,link=None):
    return '<div class="kx-clean-guide">'+header(title,desc)+'<article class="kx-guide-article">'+content+'</article>'+ (f'<a class="kx-guide-action" href="{e(link[0])}">{e(link[1])} <span aria-hidden="true">›</span></a>' if link else '')+'</div>'

def apply(public=P):
    entries=json.loads(read(public/"catalog.json"))
    groups=defaultdict(list)
    for row in entries:groups[row["collection"]].append(row)
    plan={}
    # Restore the original home presentation; the existing Guides and catalog paths remain discoverable.
    home=public/"index.html";s=read(home)
    s=strip_block(strip_block(s,"home-guides"),"set-index-home")
    # Existing three field-guide tiles already provide the right navigation.
    s=s.replace('href="/guides/#value"','href="/guides/card-values/"').replace('href="/guides/#rarity"','href="/guides/rarities/"')
    plan[home]=s
    cat=public/"cards/index.html";s=read(cat)
    s=strip_block(strip_block(s,"catalog-guides"),"sets-index")
    s=replace_once(s,r"<h1>.*?</h1>","<h1>Find your cards.</h1>")
    s=re.sub(r'(<section id="browse"><div class="sectionhead"><h2>Browse collections</h2>)(?:<a[^>]*>.*?</a>)?</div>',lambda m:m[1]+'<a class="kx-inline-action" href="/sets/">By set ›</a></div>',s,count=1,flags=re.S)
    assert 'href="/sets/"' in s
    plan[cat]=s
    for name,rows in groups.items():
        route=rows[0]["url"].rsplit("/",2)[0]+"/";f=public/route.strip("/")/"index.html";s=read(f)
        # Concise original hero, with one functional set selector. No duplicated value/binder links.
        details=re.findall(r'<details class="kx-seo-sets">.*?</details>',s,re.S)
        assert len(details)==1
        hero=f'<div class="pagehero kx-seo-collection kx-clean-collection"><div class="kicker">KAYOU / CARD CHECKLIST</div><h1>{e(name)}</h1><p>{len(rows):,} catalog entries</p><div class="kx-collection-actions"><a class="email-button" href="{search_link(name)}">Search this collection</a>{details[0]}</div></div>'
        plan[f]=replace_once(s,r'<div class="pagehero[^"]*">.*?</div>(?=<ul class="cardlinks visualgrid collection-list">)',hero)
    # Keep canonical breadcrumbs in markup and JSON-LD, without the current card number repeated above its image.
    for row in entries:
        path=public/row["url"].strip("/")/"index.html";s=read(path)
        s=strip_block(s,"card-guides")
        # Breadcrumb last item is repeated in the existing card title/code; keep useful parents only.
        s=re.sub(r'(<nav class="kx-crumbs" aria-label="Breadcrumb">.*?)\s*<span aria-hidden="true">/</span>\s*<span aria-current="page">[^<]*</span></nav>',r'\1</nav>',s,count=1,flags=re.S)
        plan[path]=s
    # Compact individual checklist hero: actual set name, card count, available values and expandable rarity breakdown.
    for f in public.glob("cards/*/sets/*/index.html"):
        s=read(f);m=re.search(r'<div class="pagehero kx-set-hero[^"]*">.*?</div>(?=<ul class="cardlinks visualgrid collection-list">)',s,re.S)
        assert m
        hero=m[0];k=re.search(r'<div class="kicker">(.*?)</div>',hero,re.S)[1];h=re.search(r'<h1>(.*?)</h1>',hero,re.S)[1]
        counts=re.findall(r'<b>([\d,]+)</b><span>(?:Catalog entries|Priced cards)</span>',hero)
        if not counts:
            counts=re.findall(r'<b>([\d,]+)</b> (?:cards|priced)',hero)
        assert len(counts)==2,(f,counts)
        details=re.search(r'<details class="kx-seo-sets">.*?</details>',hero,re.S)[0]
        new=f'<div class="pagehero kx-set-hero kx-clean-set"><div class="kicker">{k}</div><h1>{h}</h1><p class="kx-set-summary"><span><b>{counts[0]}</b> cards</span><span><b>{counts[1]}</b> priced</span></p>{details}</div>'
        plan[f]=s.replace(hero,new,1)
    f=public/"sets/index.html";s=read(f)
    s=replace_once(s,r'<div class="(?:pagehero kx-set-hero[^"]*|kx-clean-heading)">.*?</div>(?=<section class="kx-set-section">)',header("Card sets", "Browse the checklists by collection and edition.", "THE CARD LIBRARY",False))
    s=re.sub(r'(<div class="sectionhead"><h2>[^<]+</h2>)<a href="[^"]+">All cards</a></div>',r'\1</div>',s)
    plan[f]=s
    # One unified guide directory; no duplicated bulky tiles or plain list of unrelated links.
    f=public/"guides/index.html"
    directory=[
      ("identify","/guides/#identify-detail","Identify a card","Find the printed code and exact artwork."),
      ("value","/guides/card-values/","Card values","Compare market estimates by collection."),
      ("rarity","/guides/rarities/","Card rarities","Understand each set's rarity codes."),
      ("sets","/sets/","Set checklists","See every card in an edition."),
      ("binder","/guides/digital-binder/","Digital binder","Organize and track your collection."),
      ("numbered","/guides/numbered-cards/","Serialized cards","Recognize factory-numbered copies."),
      ("grading","/guides/card-grading/","Card grading","Understand raw and graded cards."),
    ]
    identify='<details id="identify" class="kx-guide-expand"><summary><span class="kx-guide-copy"><strong>Identify a card</strong><small>Find the printed code and exact artwork.</small></span><span class="kx-guide-chevron" aria-hidden="true">›</span></summary><p>Find the printed card number, then compare the character, artwork, series, language and variant in the catalog.</p><a class="kx-guide-action" href="/cards/">Search the catalog <span aria-hidden="true">›</span></a></details>'
    cards=identify+''.join(f'<a id="{name}" href="{path}" class="kx-guide-row"><span class="kx-guide-copy"><strong>{e(title)}</strong><small>{e(desc)}</small></span><span class="kx-guide-chevron" aria-hidden="true">›</span></a>' for name,path,title,desc in directory if name!="identify")
    body='<div class="kx-clean-guide">'+header("Collector guides","A practical reference for Kayou collectors.","COLLECTOR ACADEMY",False)+f'<div class="kx-guide-directory">{cards}</div></div>'
    plan[f]=main(read(f),body)
    # Use the same artwork-led collection tiles already used by the existing catalog homepage.
    tiles=""
    for name,rows in sorted(groups.items()):
        route=rows[0]["url"].rsplit("/",2)[0]+"/"
        tiles+=f'<a href="{e(route)}?sort=value-desc" aria-label="{e(name)} card values"><strong>{e(name)}</strong><span>{len(rows):,} entries ›</span></a>'
    body='<div class="kx-clean-guide">'+header("Card price guide","Select a collection to view available market values.")+'<div class="collectiontiles kx-price-tiles" data-collections>'+tiles+'</div><article class="kx-guide-article"><h2>Understanding prices</h2><p>Match the exact card code, printing, language and condition. Prices refer to raw near-mint estimates where available.</p><p>Completed sales and reference estimates are different. Missing prices mean there is insufficient usable data; an estimate is not a guaranteed sale price.</p></article></div>'
    f=public/"guides/card-values/index.html";plan[f]=main(read(f),body)
    f=public/"guides/digital-binder/index.html"
    body=article("Digital binder","Personal collection management, coming to the mobile app.",'<h2>Organize your collection</h2><ul><li>Find cards by printed number, character or photo.</li><li>Record raw and graded copies separately, including condition and acquisition costs.</li><li>Track available values and use the watchlist for marketplace items.</li></ul><p>The public catalog is free to browse today. Personal binders and the marketplace will be available in the iOS and Android app.</p>',("/cards/","Browse the card library"))
    plan[f]=main(read(f),body)
    f=public/"guides/rarities/index.html"
    plan[f]=main(read(f),article("Card rarities","Rarity codes vary between Kayou sets.",'<h2>Understand rarity codes</h2><p>R, SR, SSR, UR, SP, CR and other labels identify rarities within a specific set. PR identifies promotional cards, including event giveaways and purchase bonuses. Some promo families have distinct PR1 or PR2 markings. Names, order and pull rates may differ between editions.</p><h2>Match the exact card</h2><p>Look for the complete card number, including diamonds and suffixes, and match its artwork, language and edition. A checklist count does not establish pull rates.</p><p>Rarity and market value are different. Demand, condition, print run and completed sales all matter.</p>',("/sets/","Browse set checklists")))
    f=public/"guides/numbered-cards/index.html"
    plan[f]=main(read(f),article("Serialized cards","Identify factory-numbered Kayou cards.",'<h2>What is a serial number?</h2><p>A stamp such as 015/150 identifies a specific copy from a stated limited run. A printed card code identifies the card design, not the individual serial number.</p><h2>What to check</h2><ul><li>Compare artwork, rarity, set, card code and factory stamp.</li><li>Do not confuse a grading certification number with the print-run number.</li><li>First, last or unusually low serials may carry a premium; compare ordinary copies separately.</li></ul><p>A serial number alone does not guarantee a market value.</p>',("/cards/","Find a card by its code")))
    f=public/"guides/card-grading/index.html"
    plan[f]=main(read(f),article("Card grading","Compare raw cards and professional grades.",'<h2>Raw vs. graded</h2><p>A professionally graded card has an assigned grading company and grade. Companies such as PSA, BGS, CGC, TAG and ACE use their own standards and designations.</p><h2>Compare like with like</h2><ul><li>Match the card code, printing, language and exact grade.</li><li>Keep special designations, such as BGS Black Label, separate from ordinary grades.</li><li>Inspect raw cards for centering, corners, edges and surface damage.</li></ul><p>Raw and graded values are separate; where verified evidence is insufficient, no reliable value should be inferred.</p>',("/guides/card-values/","Explore the price guide")))
    css=public/"styles.css";s=read(css)
    clean_css='''\n/* kx-visual-cleanup: compact collector-first layout */
.kx-clean-heading{margin:0 0 20px}
.kx-clean-heading h1{font-size:clamp(29px,4.5vw,44px);line-height:1.15;margin:9px 0 7px}
.kx-clean-heading p{font-size:15px;line-height:1.5;color:var(--muted);margin:0}
.kx-small-back{display:inline-flex;align-items:center;min-height:32px;margin:0 0 14px;color:var(--muted)!important;text-decoration:none!important;font-size:13px}
.kx-clean-guide{width:min(100%,1000px);margin:0 auto}
.kx-guide-directory{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin:12px 0 24px}
.kx-guide-row{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:13px 15px;border:1px solid #45403a;border-radius:11px;min-height:66px;background:linear-gradient(135deg,#1c1a18,#141518);text-decoration:none!important}
.kx-guide-row:hover,.kx-guide-row:focus-visible{border-color:#c49b60}.kx-guide-expand{border:1px solid #45403a;border-radius:11px;background:linear-gradient(135deg,#1c1a18,#141518);overflow:hidden}.kx-guide-expand summary{min-height:66px;list-style:none;display:flex;align-items:center;justify-content:space-between;gap:12px;padding:13px 15px;cursor:pointer}.kx-guide-expand summary::-webkit-details-marker{display:none}.kx-guide-expand[open] .kx-guide-chevron{transform:rotate(90deg)}.kx-guide-expand p{margin:0;padding:0 15px 5px;color:var(--muted);font-size:14px;line-height:1.55}.kx-guide-expand .kx-guide-action{margin:0 15px 7px}.kx-guide-expand strong{font-size:16px;line-height:1.25;color:var(--ink)}.kx-guide-expand small{font-size:13px;color:var(--muted);line-height:1.4}
.kx-guide-copy{display:flex;flex-direction:column;gap:3px;min-width:0}
.kx-guide-row strong{font-size:16px;line-height:1.25;color:var(--ink)}
.kx-guide-row small{font-size:13px;color:var(--muted);line-height:1.4}
.kx-guide-chevron{font-size:24px;line-height:1;color:#d8b477}
.kx-guide-article{margin:17px 0 20px;padding:18px 20px;border:1px solid var(--line);border-radius:12px;background:#151619;line-height:1.55}
.kx-guide-article h2{font-size:19px;margin:0 0 9px;line-height:1.25}
.kx-guide-article h2:not(:first-child){margin-top:22px}
.kx-guide-article p{font-size:14px;color:var(--muted);margin:8px 0;line-height:1.65}
.kx-guide-article ul{padding-left:20px;margin:8px 0 12px}
.kx-guide-article li{font-size:14px;color:var(--muted);margin:5px 0;line-height:1.55}
.kx-guide-action{display:inline-flex;align-items:center;gap:8px;font-size:14px;font-weight:650;min-height:40px;color:#e7bd79!important;text-decoration:none!important}
.kx-price-tiles{margin:8px 0 20px!important;grid-template-columns:repeat(4,minmax(0,1fr))}
.kx-price-tiles a{min-height:190px;padding:14px;gap:3px}
.kx-price-tiles strong{font-size:18px;line-height:1.25}
.kx-price-tiles span{font-size:12px}
.kx-clean-collection{padding:17px 19px!important; margin-bottom:16px!important}
.kx-clean-collection h1{margin:8px 0 6px!important;font-size:clamp(29px,4.2vw,45px)}
.kx-clean-collection>p{margin:0 0 12px!important;font-size:14px}
.kx-collection-actions{display:flex;gap:12px;align-items:flex-start;flex-wrap:wrap}
.kx-collection-actions .email-button{padding:10px 13px;min-height:39px;font-size:13px}
.kx-collection-actions .kx-seo-sets{margin:0;flex:1;min-width:160px}
.kx-collection-actions .kx-seo-sets summary{padding:9px 0;min-height:39px;font-size:13px}
.kx-collection-actions details[open]{flex-basis:100%}
.kx-clean-set{padding:15px 18px!important;margin-bottom:14px!important}
.kx-clean-set h1{margin:7px 0 6px!important;font-size:clamp(27px,4vw,40px)}
.kx-set-summary{display:flex;gap:15px;flex-wrap:wrap;margin:5px 0 8px!important;font-size:13px!important;color:var(--muted)}
.kx-set-summary b{color:#d8b477}
.kx-clean-set .kx-seo-sets{margin:4px 0 0}
.kx-crumbs{margin-bottom:12px!important}
.kx-set-section{margin:17px 0!important}
.kx-set-section h2{font-size:20px!important}
.kx-set-section .kx-set-directory{margin:8px 0 16px}
.kx-inline-action{min-height:36px;display:inline-flex;align-items:center;font-size:13px;text-decoration:none!important}
@media(max-width:780px){.kx-price-tiles{grid-template-columns:repeat(2,minmax(0,1fr))}.kx-price-tiles a{min-height:165px;padding:11px}.kx-price-tiles strong{font-size:16px}}
@media(max-width:540px){.kx-guide-directory{grid-template-columns:1fr;gap:8px}.kx-guide-row,.kx-guide-expand summary{padding:11px 12px;min-height:59px}.kx-clean-heading{margin-bottom:14px}.kx-clean-heading h1{font-size:29px}.kx-clean-heading p{font-size:14px}.kx-guide-article{padding:14px 15px}.kx-small-back{margin-bottom:8px}.kx-price-tiles{gap:9px}.kx-price-tiles a{min-height:150px}.kx-guide-article h2{font-size:18px}.kx-collection-actions{gap:9px}.kx-collection-actions .kx-seo-sets{min-width:105px}.kx-clean-collection,.kx-clean-set{padding:14px!important}.kx-clean-collection .kicker,.kx-clean-set .kicker{font-size:10px}.kx-clean-set h1{font-size:27px}.kx-set-summary{font-size:13px!important}}
/* /kx-visual-cleanup */
'''
    s=re.sub(r'/\* kx-visual-cleanup: compact collector-first layout \*/.*?/\* /kx-visual-cleanup \*/\n?',"",s,flags=re.S).rstrip()+"\n"+clean_css
    plan[css]=s
    # Respect the value-sorting link on price guide tiles as an actual default, not just a label.
    js=public/"collection-sort.js";s=read(js)
    insertion='  const requestedSort = new URLSearchParams(location.search).get("sort");\n  if (["name-asc","name-desc","value-desc","value-asc"].includes(requestedSort)) { select.value=requestedSort; select.onchange(); }\n'
    if "const requestedSort =" not in s:s=s.replace('  };\n})();','  };\n'+insertion+'})();')
    assert "const requestedSort" in s
    plan[js]=s
    for f,s in plan.items():write(f,s)
    print(f"Polished all {len(entries)} card detail pages, {len(groups)} collections, set directory and guides; metadata and data files untouched.")
if __name__=="__main__":apply()
