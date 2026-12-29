"""Read-only public catalog export; never exports accounts or prices; exports public image references."""
import urllib.parse
import argparse, sqlite3, json, pathlib, re, html, collections, hashlib, shutil
from catalog_visibility import card_is_public
from catalog_set_labels import labels_for, set_label_markup
from catalog_rarity_badges import title_html, write_assets
P=pathlib.Path(__file__).resolve().parents[1]/'public'; BASE='https://kayouexchange.com'
def esc(s): return html.escape(str(s),quote=True)
def display_rarity(s): return re.sub(r'^Diamond\s+', '\u25c7 ', str(s or ''), flags=re.I)
def slug(s): return re.sub(r'[^a-z0-9]+','-',s.lower()).strip('-') or 'card'
def art(image,label,large=False):
 return f'<div class="cardart">'+(f'<img src="{esc(image)}" alt="{esc(label)}" loading="{"eager" if large else "lazy"}" decoding="async" referrerpolicy="no-referrer">' if image else '<span>Image unavailable</span>')+'</div>'
def page(path,title,desc,body,lang='en'):
 url=BASE+path; f=P/path.strip('/')/'index.html'; f.parent.mkdir(parents=True,exist_ok=True)
 f.write_text(f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)} | Kayou Exchange</title><meta name="description" content="{esc(desc)}"><link rel="canonical" href="{url}"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{url}"><meta property="og:type" content="website"><link rel="stylesheet" href="/styles.css"><script src="/visual.js" defer></script></head><body><header class="webnav"><a class="brand" href="/" aria-label="Kayou Exchange home"><svg viewBox="0 0 48 48" aria-hidden="true"><rect x=".5" y=".5" width="47" height="47" rx="11" fill="#171415" stroke="#aa8550"/><path d="M11 11v26m0-13L24 11M11 24l13 13M25 11l13 26m0-26L25 37" fill="none" stroke="#e7bd79" stroke-width="2.7" stroke-linejoin="round"/></svg><span>KAYOU<small>EXCHANGE</small></span></a><nav><a href="/cards/">Card database</a> <a href="/guides/">Guides</a> <a href="/es/">Español</a> <a class="header-contact" href="mailto:support@kayouexchange.com">Contact Us</a></nav></header><main class="webcontent">{body}</main><footer><a href="/">Kayou Exchange · App coming soon</a><a href="mailto:support@kayouexchange.com">Support</a></footer></body></html>''',encoding='utf-8'); urls.append(url)
urls=[BASE+'/']
a=argparse.ArgumentParser(); a.add_argument('database'); a.add_argument('--art-dir',type=pathlib.Path,help='Existing authorized catalog-art directory'); a.add_argument('--canonical-index',type=pathlib.Path,help='Prior full catalog index when restoring hidden card URLs'); args=a.parse_args(); db=pathlib.Path(args.database).resolve(); c=sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)
rows=c.execute('select franchise, number, character, rarity, series, language, variant, image from cards').fetchall(); c.close()
# Keep previously published canonical card URLs when refreshing catalog metadata.
prior_paths={}
existing_index=args.canonical_index or P/'catalog.json'
if existing_index.is_file():
 for item in json.loads(existing_index.read_text(encoding='utf-8')):
  k=tuple(str(item.get(x) or '').strip() for x in ('collection','number','name','rarity','series','language','variant'))
  u=item.get('url','')
  legacy_sea_url=(k[:3]==('Naruto','NREA02-◇UR-004L3','Itachi Uchiha (SEA exclusive)') and u=='/cards/naruto/nrea02-ur-004sea-d5ef41aa9356/')
  if not re.fullmatch(r'/cards/[a-z0-9-]+/[a-z0-9-]+-[a-f0-9]{12}/',u) or (not u.startswith(f'/cards/{slug(k[0])}/{slug(k[1])}-') and not legacy_sea_url):
   raise ValueError('Invalid existing canonical URL')
  if k in prior_paths and prior_paths[k]!=u:raise ValueError('Duplicate canonical identity')
  prior_paths[k]=u
groups=collections.defaultdict(list); seen=set(); seen_paths=set(); index=[]
for row in rows:
 r=[str(x or '').strip() for x in row[:7]]; image=str(row[7] or '').strip(); parsed=urllib.parse.urlsplit(image);
 if not card_is_public(r[5]): continue
 if parsed.scheme=='https' and parsed.hostname and not parsed.username and not parsed.password: pass
 elif re.fullmatch(r'/catalog-art/[a-f0-9]{64}\.(?:webp|png|jpg|jpeg)',image) and (args.art_dir or db.parent/'catalog_art').is_dir() and ((args.art_dir or db.parent/'catalog_art')/pathlib.Path(image).name).is_file():
  dest=P/image.lstrip('/'); dest.parent.mkdir(exist_ok=True); shutil.copyfile((args.art_dir or db.parent/'catalog_art')/dest.name,dest)
 else: image=''
 franchise,number,character,rarity,series,language,variant=r
 if not franchise or not number or tuple(r) in seen: continue
 seen.add(tuple(r)); key=hashlib.sha256(json.dumps(r).encode()).hexdigest()[:12]; path=prior_paths.get(tuple(r),f'/cards/{slug(franchise)}/{slug(number)}-{key}/');
 if path in seen_paths:raise ValueError('Duplicate canonical card URL')
 seen_paths.add(path); groups[franchise].append((r,path,image)); index.append({'name':character,'number':number,'collection':franchise,'rarity':rarity,'series':series,'language':language,'variant':variant,'url':path,'image':image})
if not index: raise SystemExit('No valid catalog records; existing site unchanged')
set_labels=labels_for(index)
write_assets(index,P)
# Rebuild only the deployment artwork set; source artwork remains in the authorized source directory.
used_art={pathlib.Path(item['image']).name for item in index if item['image'].startswith('/catalog-art/')}
for deployed in (P/'catalog-art').glob('*'):
 if deployed.is_file() and re.fullmatch(r'[a-f0-9]{64}\.(?:webp|png|jpg|jpeg)',deployed.name) and deployed.name not in used_art:
  deployed.unlink()
if (P/'cards').exists(): shutil.rmtree(P/'cards')
for franchise,items in sorted(groups.items()):
 path=f'/cards/{slug(franchise)}/'; links=[]
 for r,u,image in sorted(items):
  _,num,name,rarity,series,language,variant=r; title=f'{name or num} — {num} ({franchise})'; desc=f'Identify {franchise} card {num}. Character: {name or "not recorded"}. Rarity: {rarity or "not recorded"}. Set: {series or "not recorded"}.'
  details=''.join(f'<dt>{esc(k)}</dt><dd>{esc(v or "Not recorded")}</dd>' for k,v in zip(['Collection','Card number','Character','Rarity','Series','Language','Variant'],r)); page(u,title,desc,f'<a href="{path}">← {esc(franchise)} checklist</a><div class="detailgrid">{art(image,title,True)}<div><div class="kicker">{esc(franchise)} / CARD REFERENCE</div><h1>{esc(name or num)}</h1><p class="cardcode">{esc(num)}</p><dl>{details}</dl><p>Market value: not yet published.</p></div></div><section class="webpanel"><h2>Do more with your cards</h2><p>Photo identification, personal binders and buying and selling are exclusive to the upcoming mobile app.</p><a class="email-button" href="/#download">Explore the app</a></section>'); links.append(f'<li><a href="{u}">{art(image,name+" "+num)}{title_html(esc(name or num),franchise,rarity)}<small>{esc(num)}</small>{set_label_markup(set_labels.get(u))}</a></li>')
 page(path,franchise+' Kayou card checklist',f'Browse {len(items)} catalog entries for {franchise} by card number and character.',f'<div class="pagehero"><div class="kicker">COLLECTION / CARD LIBRARY</div><h1>{esc(franchise)}</h1><p>{len(items):,} catalog entries</p><a class="email-button" href="/cards/?collection={esc(urllib.parse.quote(franchise))}">Search this collection</a></div><ul class="cardlinks visualgrid collection-list">'+''.join(links)+'</ul><script src="/collection-sort.js" defer></script>')
links=''.join(f'<a href="/cards/{slug(k)}/"><small>COLLECTION</small><strong>{esc(k)}</strong><span>{len(v):,} entries →</span></a>' for k,v in sorted(groups.items()))
page('/cards/','Kayou card database and checklists','Search Kayou cards by character, card number, rarity and collection.',f'<div class="pagehero"><div class="kicker">THE CARD LIBRARY</div><h1>Find your cards.</h1><p>Explore {len(index):,} catalog entries across {len(groups)} collections.</p></div><section class="searchpanel"><label for="query">Search the catalog</label><input id="query" type="search" placeholder="Character or card number"><div id="filters" class="filters"></div></section><p id="result-status" aria-live="polite"></p><ul id="results" class="cardlinks visualgrid"></ul><section id="browse"><div class="sectionhead"><h2>Browse collections</h2></div><div class="collectiontiles" data-collections>{links}</div></section><script src="/catalog-search.js" defer></script>')
page('/guides/','Kayou card identification and rarity guide','Learn how to identify Kayou cards by printed card number, collection and rarity.', '<div class="pagehero"><div class="kicker">COLLECTOR ACADEMY / FIELD GUIDE</div><h1>Know your cards.</h1><p>A practical guide to identification, rarity and value.</p></div><div class="guide-layout"><aside><div class="kicker">IN THIS GUIDE</div><a href="#identify">01 Identify a card</a><a href="#rarity">02 Understand rarity</a><a href="#value">03 Research value</a></aside><article><section id="identify"><div class="kicker">01 / IDENTIFICATION</div><h2>How to identify a Kayou card</h2><p>Find the printed card number, usually near an edge or on the back. Search the complete number in our catalog, then compare the character, series, language and variant. Similar artwork can appear on different cards.</p></section><section id="rarity"><div class="kicker">02 / RARITY</div><h2>Understanding rarity</h2><p>Codes such as R, SR, SSR and UR appear in many Kayou sets. Their meaning and distribution can vary by collection; rarity alone does not establish market value.</p></section><section id="value"><div class="kicker">03 / VALUE</div><h2>How much is my card worth?</h2><p>Compare completed sales of the same card, language, variant and condition. Asking prices are not completed sales. Card pages show estimated market values with the source identified. Estimates may rely on a limited number of sales or other reference data and do not guarantee a sale price.</p><a class="email-button" href="/cards/">Search the card catalog</a></section></article></div>')
page('/es/','Catálogo de cartas Kayou','Busca cartas Kayou por número o personaje y descubre la próxima aplicación.', '<h1>Descubre tus cartas Kayou</h1><p>Consulta nuestro catálogo público por número de carta o personaje. El escáner, las colecciones personales y el mercado estarán disponibles exclusivamente en la aplicación móvil para Android e iOS.</p><a href="/cards/">Consultar catálogo (en inglés)</a><h2>Cómo identificar una carta</h2><p>Busca el número impreso y compara la colección, el personaje y la rareza. La rareza no determina por sí sola el precio.</p><a href="mailto:support@kayouexchange.com">Contacto</a>', 'es')
(P/'catalog.json').write_text(json.dumps(index,ensure_ascii=False,separators=(',',':')),encoding='utf-8'); (P/'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: '+BASE+'/sitemap.xml\n'); (P/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+esc(u)+'</loc></url>' for u in urls)+'</urlset>'); print(len(index),'entries;',len(urls),'URLs')
# Reapply public landing-page SEO without changing generated card records.
from improve_discovery import apply as apply_discovery
apply_discovery(P)
from extend_discovery import apply as apply_extended_discovery
apply_extended_discovery(P)
