"""Search-visible set checklists and card metadata derived from the published catalog.
Never changes catalog.json, prices, existing card paths, artwork or app redirects.
"""
from collections import Counter, defaultdict
from pathlib import Path
import json, re, xml.etree.ElementTree as ET
from improve_discovery import P, BASE, e, read, write, metadata, replace_once, add_once, search_link

def slug(s):
    return re.sub(r"[^a-z0-9]+","-",s.lower()).strip("-")

def set_name(r):
    series, variant = r.get("series") or "Unspecified set", r.get("variant") or ""
    if r["collection"]=="My Little Pony" and variant not in ("","Unspecified","Normal"):
        if series=="Booster Pack": return f"{variant} Booster Pack"
        if series=="Friendships Begin": return f"{series} - {variant}"
        return f"{series} {variant}"
    return series

def card_path(r):
    return r["url"].rsplit("/",2)[0]+"/"

def sets_for(data):
    sets=defaultdict(list)
    for r in data: sets[(r["collection"],set_name(r))].append(r)
    return sets

def set_route(rows):
    return card_path(rows[0])+"sets/"+slug(set_name(rows[0]))+"/"

def breadcrumbs(items):
    entries = [{"@type":"ListItem","position":i+1,"name":name,"item":BASE+url} for i,(name,url) in enumerate(items)]
    raw = json.dumps({"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":entries},ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    nav = '<nav class="kx-crumbs" aria-label="Breadcrumb">' + ' <span aria-hidden="true">/</span> '.join(f'<a href="{e(url)}">{e(name)}</a>' for name,url in items[:-1]) + ' <span aria-hidden="true">/</span> <span aria-current="page">'+e(items[-1][0])+'</span></nav>'
    return nav, '<script type="application/ld+json">'+raw+'</script>'

def replace_breadcrumbs(text,items,old_pattern=None):
    nav, schema = breadcrumbs(items)
    if old_pattern and not '<!-- kx-seo:breadcrumbs -->' in text:
        text = replace_once(text,old_pattern,'<!-- kx-seo:breadcrumbs -->'+nav+'<!-- /kx-seo:breadcrumbs -->')
    else:
        text = add_once(text,"breadcrumbs",nav,'<div class="pagehero')
    return add_once(text,"breadcrumb-schema",schema,"</head>")

def page_at(template,path,title,desc,body):
    page=metadata(template,title,desc)
    page=replace_once(page,r'<link rel="canonical" href="[^"]+">',f'<link rel="canonical" href="{BASE+path}">')
    page=replace_once(page,r'<meta property="og:url" content="[^"]+">',f'<meta property="og:url" content="{BASE+path}">')
    # The source template can be regenerated independently: keep only its shared shell.
    page=re.sub(r"<!-- kx-seo:breadcrumb-schema -->.*?<!-- /kx-seo:breadcrumb-schema -->","",page,flags=re.S)
    return replace_once(page,r'<main class="webcontent">.*?</main>',f'<main class="webcontent">{body}</main>')

def apply(public=P):
    data=json.loads(read(public/"catalog.json"))
    groups=sets_for(data)
    routes={k:set_route(v) for k,v in groups.items()}
    if len(routes)!=len(set(routes.values())): raise ValueError("Set URL collision")
    by_franchise=defaultdict(list)
    for k,v in groups.items(): by_franchise[k[0]].append((k,v))
    plan={}
    guide=public/"guides/index.html"; template=read(guide)
    tiles={}
    franchise_pages={}
    for franchise, collections in by_franchise.items():
        rows=[r for k,v in collections for r in v]
        f=public/card_path(rows[0]).strip("/")/"index.html"
        original=read(f)
        franchise_pages[franchise]=f
        tile=re.compile(r'<li><a href="(/cards/[a-z0-9-]+/[a-z0-9-]+-[a-f0-9]{12}/)">.*?</a></li>',re.S)
        for m in tile.finditer(original):
            if m[1] in tiles: raise ValueError("Duplicate tile")
            tiles[m[1]]=m[0]
        cards=sum(len(v) for k,v in collections)
        set_links=''.join(f'<a class="kx-set-link" href="{e(routes[k])}"><span>{e(k[1])}</span><small>{len(v):,} cards <span aria-hidden="true">›</span></small></a>' for k,v in sorted(collections))
        details=f'<details class="kx-seo-sets"><summary>Browse {len(collections)} sets</summary><div class="kx-set-directory">{set_links}</div></details>'
        updated=replace_once(original,r'<details class="kx-seo-sets">.*?</details>',details)
        plan[f]=updated
    assert set(tiles)=={r["url"] for r in data}
    for k,rows in groups.items():
        franchise,name=k; path=routes[k]
        title=f"{franchise} Kayou {name} Card List & Values"
        desc=f"Browse {len(rows):,} {franchise} Kayou {name} card entries with images, printed card numbers, rarity and market values where available."
        rarities=Counter(r.get("rarity") or "Unrecorded" for r in rows)
        priced=sum("market_value_cents" in r for r in rows)
        rare=''.join(f'<span class="kx-rarity-stat"><b>{e(re.sub("^Diamond"+chr(92)+"s+", "◇ ", rarity, flags=re.I))}</b> {n}</span>' for rarity,n in sorted(rarities.items()))
        hero=f'<div class="pagehero kx-set-hero"><div class="kicker">{e(franchise)} / KAYOU CHECKLIST</div><h1>{e(name)}</h1><p>{e(franchise)} Kayou card list &amp; market values.</p><div class="kx-set-stats"><div><b>{len(rows):,}</b><span>Catalog entries</span></div><div><b>{len(rarities)}</b><span>Rarity codes</span></div><div><b>{priced:,}</b><span>Priced cards</span></div></div><details class="kx-seo-sets"><summary>Rarity breakdown</summary><div class="kx-rarity-list">{rare}</div></details><div class="kx-seo-links"><a href="{e(card_path(rows[0]))}">All {e(franchise)} cards</a><a href="/guides/card-values/">About card values</a></div></div>'
        # Use the original, already validated static card tiles in exactly the same order.
        tilelist=''.join(tiles[r["url"]] for r in sorted(rows,key=lambda r:(r["number"],r["name"],r["rarity"],r["variant"])))
        body=hero+'<ul class="cardlinks visualgrid collection-list">'+tilelist+'</ul><script src="/collection-sort.js" defer></script>'
        page=page_at(template,path,title,desc,body)
        page=replace_breadcrumbs(page,[("Card database","/cards/"),(franchise,card_path(rows[0])),(name,path)])
        plan[public/path.strip("/")/"index.html"]=page

    # Keep the original canonical/OG URL, card detail, image URL and valuation markup byte-for-byte.
    identity_counts=Counter((r["collection"],r["name"],r["number"]) for r in data)
    for r in data:
        franchise,name,num = r["collection"],r["name"] or "Card",r["number"]
        label=set_name(r); path=r["url"]; f=public/path.strip("/")/"index.html"; original=read(f)
        precise=f"{name} {num} - {franchise} Kayou Card"
        if identity_counts[(franchise,r["name"],num)]>1: precise=f"{name} {num} - {franchise} Kayou {label}"
        desc=f"Identify {name}, {num}, from {franchise} Kayou {label}. Rarity: {r['rarity'] or 'not recorded'}. Language: {r['language'] or 'not recorded'}. View the card image and market value where available."
        page=metadata(original,precise,desc)
        labelalt=f"{name} {num} - {franchise} Kayou {label} card"
        if r.get("image"):
            page=replace_once(page,r'(<img src="[^"]+" alt=")[^"]*"',f'<img src="{e(r["image"])}" alt="{e(labelalt)}"')
            imageurl=r["image"] if r["image"].startswith("https://") else BASE+r["image"]
            page=add_once(page,"card-image",f'<meta property="og:image" content="{e(imageurl)}"><meta property="og:image:alt" content="{e(labelalt)}">',"</head>")
        page=replace_breadcrumbs(page,[("Card database","/cards/"),(franchise,card_path(r)),(label,routes[(franchise,label)]),(num,path)],old_pattern=r'(?<=<main class="webcontent">)<a href="/cards/[^"]+/">.*?</a>')
        # Show guide links without crowding the card details panel.
        page=add_once(page,"card-guides",'<div class="kx-seo-links kx-card-guide-links"><a href="/guides/rarities/">Rarities</a><a href="/guides/numbered-cards/">Numbered cards</a><a href="/guides/card-grading/">Card grading</a></div>',"</main>")
        # Guard the existing authoritative valuation markup.
        val=r'<p class="catalog-market-value">.*?</p>|<p>Market value: not yet published\.</p>'
        assert re.findall(val,page,re.S)==re.findall(val,original,re.S)
        assert re.findall(r'<link rel="canonical" href="[^"]+">',page)==re.findall(r'<link rel="canonical" href="[^"]+">',original)
        plan[f]=page

    set_index_path="/sets/"
    sections=[]
    for franchise,collections in sorted(by_franchise.items()):
        rows=[r for k,v in collections for r in v]
        sub=''.join(f'<a class="kx-set-link" href="{e(routes[k])}"><span>{e(k[1])}</span><small>{len(v):,} cards <span aria-hidden="true">›</span></small></a>' for k,v in sorted(collections))
        sections.append(f'<section class="kx-set-section"><div class="sectionhead"><h2>{e(franchise)}</h2><a href="{e(card_path(rows[0]))}">All cards</a></div><div class="kx-set-directory">{sub}</div></section>')
    index_body=f'<div class="pagehero kx-set-hero"><div class="kicker">THE CARD LIBRARY / SET CHECKLISTS</div><h1>Kayou Card Sets &amp; Checklists</h1><p>Browse {len(groups)} sets and editions across {len(by_franchise)} collections. Find card numbers, images, rarities and available values for the exact printing you collect.</p></div>'+''.join(sections)
    plan[public/"sets/index.html"]=page_at(template,set_index_path,"Kayou Card Sets & Checklists","Browse Kayou set checklists across Naruto, My Little Pony, KPop Demon Hunters, Demon Slayer, Monster Jam, tokidoki and Winx Club. Card numbers, artwork and market values.",index_body)
    guides=[
        ("rarities","Kayou Card Rarity Guide: R, SR, SSR, UR, SP & More","Learn how Kayou rarity codes vary by franchise and set, and compare rare cards without confusing rarity with market value.",
         '<section class="webpanel"><h2>What do Kayou rarity codes mean?</h2><p>Cards may have letter codes such as R, SR, SSR, UR, SP, CR, SE or others. PR identifies promotional cards, including event giveaways and purchase bonuses. Some promo families have distinct PR1 or PR2 markings. A code identifies a rarity within a particular set. Names, order and pull rates can differ between sets, so avoid using one universal rarity ladder for all Kayou cards.</p><h2>How to find a rare card</h2><ol><li>Find the complete printed card number, including diamonds or suffixes.</li><li>Compare the set and artwork; variants with similar names can have different scarcity.</li><li>Check the actual rarity breakdown on its set checklist.</li></ol><p>Rarity is not the same as market value. Demand, print run, condition and genuine completed sales can make a less rare card more valuable. Do not infer the chance of pulling a card from the number of distinct cards in a checklist.</p><a href="/sets/">Browse all set rarity breakdowns</a></section>'),
        ("numbered-cards","Serialized & Numbered Kayou Cards","Understand factory serial numbers, print runs and why exact variants matter when identifying or valuing numbered Kayou cards.",
         '<section class="webpanel"><h2>What is a serialized card?</h2><p>A factory stamp such as 015/150 identifies a specific copy from a limited print run. The denominator is the stated total for that numbered run, while the first number identifies the copy. A printed checklist code such as NRSA04-SP-008L5 is a card identifier, not a serial number.</p><h2>What to verify before buying</h2><ul><li>Compare the artwork, rarity, set, printed card code and the factory stamp.</li><li>Do not assume every card with similar artwork belongs to a numbered run.</li><li>Distinguish a factory stamp from a grader certification number or a seller-provided number.</li><li>Very low numbers, first/last copies and unusual serials may command special premiums; compare ordinary copies separately.</li></ul><p>Kayou Exchange keeps exact printings distinct. A number alone does not guarantee a sale price. Check our card pages for the appropriate published market estimate, and keep special copies separate in your own records.</p><a href="/cards/">Find a card by its exact code</a></section>'),
        ("card-grading","Kayou Card Grading Guide: Raw, PSA, BGS, CGC, TAG & ACE","Understand raw and professionally graded Kayou cards, the impact of condition, and how to compare exact grades and grading companies.",
         '<section class="webpanel"><h2>Raw vs. graded cards</h2><p>A raw card is not professionally authenticated and graded in a recognized holder. A graded card has a company and a grade; each company applies its own scale and designations. A grade from one service is not necessarily equivalent to that of another.</p><h2>Compare like with like</h2><ul><li>Match the complete card code, set, language and variant.</li><li>Compare company, exact numeric grade and special designations separately. A BGS Black Label should not be compared as though it were an ordinary BGS 10.</li><li>Inspect raw cards for centering, corners, edges, surface wear and damage; the condition label should reflect the actual card.</li><li>When evaluating a purchase, consider grading, postage and insurance costs, not just a possible higher grade value.</li></ul><p>Our public catalog displays available raw estimates. The upcoming Kayou Exchange app includes separate graded market insights where there is usable evidence. Not every card or grade has sufficient data, and a grade does not guarantee value.</p><a href="/guides/card-values/">Learn how card values are estimated</a></section>'),
    ]
    guide_links=[]
    for slug_,title,desc,content in guides:
        path=f"/guides/{slug_}/"; guide_links.append((title,path))
        body=f'<div class="pagehero kx-set-hero"><div class="kicker">COLLECTOR ACADEMY / FIELD GUIDE</div><h1>{e(title)}</h1><p>{e(desc)}</p></div>'+content+'<section class="webpanel"><h2>Explore the catalog</h2><div class="kx-seo-links"><a href="/sets/">Set checklists</a><a href="/guides/card-values/">Price guide</a><a href="/guides/digital-binder/">Digital binder</a></div></section>'
        plan[public/path.strip("/")/"index.html"]=page_at(template,path,title,desc,body)

    guide_cards=[("Set checklists","/sets/","Browse each edition and its rarity breakdown."),("Rarities","/guides/rarities/","Understand rarity codes across franchises."),("Serialized cards","/guides/numbered-cards/","Identify numbered printings and compare exact copies."),("Card grading","/guides/card-grading/","Compare raw cards and professional grades.")]
    extra='<div class="guidegrid kx-guide-grid">'+''.join(f'<a href="{e(path)}"><span>COLLECTOR GUIDE</span><h3>{e(title)}</h3><p>{e(desc)}</p></a>' for title,path,desc in guide_cards)+'</div>'
    plan[guide]=add_once(template,"extended-guides",extra,"</main>")
    catalog=public/"cards/index.html"; plan[catalog]=add_once(read(catalog),"sets-index",'<div class="kx-seo-links"><a href="/sets/">Browse card sets and checklists</a></div>','<section class="searchpanel">')
    home=public/"index.html"; plan[home]=add_once(read(home),"set-index-home",'<div class="kx-seo-links"><a href="/sets/">Browse every Kayou set</a></div>','<section class="appband">')
    sitemap=public/"sitemap.xml"; orig=read(sitemap); root=ET.fromstring(orig)
    locs={i.text for i in root.findall("{*}url/{*}loc")}
    extra_urls={BASE+p for p in [*routes.values(),set_index_path,*[p for t,p in guide_links]]}
    added=''.join(f'<url><loc>{e(url)}</loc></url>' for url in sorted(extra_urls-locs))
    plan[sitemap]=orig.replace("</urlset>",added+"</urlset>")
    css=public/"styles.css"; orig=read(css)
    css_add='\n/* kx-seo: set directory and card breadcrumbs */\n.kx-crumbs{display:flex;flex-wrap:wrap;align-items:center;gap:5px 9px;line-height:1.4;font-size:12px;margin:0 0 20px;color:var(--muted);overflow-wrap:anywhere}.kx-crumbs a{color:var(--muted)!important;text-decoration:none!important}.kx-crumbs a:hover{text-decoration:underline!important}.kx-crumbs [aria-current=page]{color:var(--ink);font-weight:650}.kx-set-hero{margin-bottom:20px}.kx-set-hero h1{font-size:clamp(28px,4.4vw,48px);margin:12px 0 6px}.kx-set-hero>p{margin:8px 0 14px;color:var(--muted)}.kx-set-stats{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;border-block:1px solid var(--line);padding:12px 0;margin:14px 0}.kx-set-stats>div{display:flex;flex-direction:column;gap:2px;min-width:0}.kx-set-stats b{font-size:clamp(19px,3vw,30px);color:#d8b477}.kx-set-stats span{font-size:12px;color:var(--muted)}.kx-set-directory{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,265px),1fr));gap:8px;margin:12px 0 20px}.kx-set-link{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:12px 14px;border:1px solid #59462d;border-radius:10px;background:#171619;text-decoration:none!important;min-height:44px;color:var(--ink)!important}.kx-set-link:hover{border-color:#c49b60}.kx-set-link small{font-size:12px;white-space:nowrap;color:#d8b477}.kx-set-section{margin:24px 0}.kx-set-section h2{margin:0}.kx-rarity-list{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0}.kx-rarity-stat{padding:5px 9px;border:1px solid #59462d;border-radius:7px;font-size:13px;color:var(--muted)}.kx-rarity-stat b{color:#d8b477;margin-right:3px}.kx-card-guide-links{margin:16px 0 0}.kx-guide-grid{margin-top:18px}.kx-set-section .sectionhead{align-items:baseline}@media(max-width:540px){.kx-crumbs{font-size:11px;gap:5px 7px;margin-bottom:12px}.kx-set-stats span{font-size:11px}.kx-set-link{padding:10px 12px}.kx-set-directory{grid-template-columns:1fr}.kx-set-hero{margin-bottom:12px}.kx-set-hero h1{font-size:clamp(27px,7vw,38px)}}\n'
    plan[css]=orig if "/* kx-seo: set directory and card breadcrumbs */" in orig else orig+css_add
    for file,text in plan.items(): write(file,text)
    from polish_discovery import apply as polish
    polish(public)
    print(f"PASS: {len(data):,} canonical card pages; {len(groups)} exact set pages; 3 new collector guides; {len(extra_urls)} new sitemap routes.")
if __name__=="__main__": apply()
