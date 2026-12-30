"""Refresh static public card valuations from the production catalog only.
No account, listing, transaction, seller, raw sale, or test data is exported.
Run without --apply to validate and report counts. Existing card URLs and artwork remain untouched.
"""
import argparse, collections, datetime, html, json, os, pathlib, re, sqlite3, sys, time

from catalog_visibility import card_is_public
from catalog_printed_codes import canonical_identity

ROOT = pathlib.Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"
HOME = pathlib.Path.home()
CARD_FIELDS = ("franchise","number","character","rarity","series","language","variant")
SITE_FIELDS = ("collection","number","name","rarity","series","language","variant")
MARKER = re.compile(r'<p>Market value: not yet published\.</p>|<p class="catalog-market-value">.*?</p>', re.S)
VALUE_FIELDS = ("market_value_cents", "market_value_kind", "market_value_source", "market_value_as_of")
def identity(values):
    return canonical_identity(tuple(str(v or "").strip() for v in values))

def source_label(v):
    if v["value_kind"] == "sales":
        if v["market_source"] == "kx":
            return "Kayou Exchange completed sales"
        if v["market_source"] == "external":
            return "eBay completed sales"
        raise ValueError("Unexpected sale source; refuse to publish")
    source = str(v.get("reference_source") or "").lower()
    if "asking" in source:
        return "eBay asking-price reference (not a sold price)"
    if "compsapi" in source:
        return "eBay via CompsAPI (limited evidence)"
    if "ebay" in source:
        return "eBay completed-sale reference"
    if "decktradr" in source or "deckstradr" in source:
        return "Decktradr reference (not verified sales)"
    if "capsulecorp" in source:
        return "CapsuleCorp reference (not verified sales)"
    return "Reference estimate (not verified sales)"


def collection_plan(index):
    """Add just the displayed price to every priced static checklist tile."""
    lookup = {entry["url"]:entry for entry in index}
    collections_by_path = {url.rsplit("/",2)[0]+"/" for url in lookup}
    visited = set()
    plan = []
    tile = re.compile(r'(<li><a href="(/cards/[a-z0-9-]+/[a-z0-9-]+-[a-f0-9]{12}/)">)(.*?)(</a></li>)', re.S)
    old_price = re.compile(r'<small class="catalog-tile-value">[^<]*</small>')
    for url in sorted(collections_by_path):
        file = (PUBLIC/url.strip("/")/"index.html").resolve()
        if not file.is_relative_to((PUBLIC/"cards").resolve()):
            raise ValueError("Invalid collection path")
        original = file.read_text(encoding="utf-8")
        def render(m):
            card_url=m.group(2)
            if card_url not in lookup or card_url in visited:
                raise ValueError("Unexpected or duplicate collection tile")
            visited.add(card_url)
            entry=lookup[card_url]
            body=old_price.sub("",m.group(3))
            if "market_value_cents" in entry:
                body += '<small class="catalog-tile-value">$'+format(entry["market_value_cents"]/100,",.2f")+'</small>'
            return m.group(1)+body+m.group(4)
        updated=tile.sub(render,original)
        if updated!=original:plan.append((file,updated))
    if visited!=set(lookup):
        raise ValueError("Collection tiles do not match the catalog")
    return plan

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--apply", action="store_true")
    args = p.parse_args()
    db = HOME / "AppData/Local/KayouExchange-Production/kayou-production.sqlite3"
    sys.path.insert(0, str(HOME / "Desktop/Kayou v2/backend"))
    sys.dont_write_bytecode = True
    os.environ["KX_ENV"] = "production"
    from kx_valuation import valuation
    index_path = PUBLIC / "catalog.json"
    index = json.loads(index_path.read_text(encoding="utf-8"))
    now = int(time.time())
    as_of = datetime.datetime.fromtimestamp(now, datetime.timezone.utc).date().isoformat()
    plan = []
    counts = collections.Counter()
    franchise_counts = collections.Counter()
    seen = set()
    with sqlite3.connect(db.resolve().as_uri()+"?mode=ro", uri=True) as conn:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA query_only=ON")
        conn.execute("BEGIN")
        by_key = {}
        for r in conn.execute("SELECT id,"+",".join(CARD_FIELDS)+" FROM cards"):
            key = identity(r[k] for k in CARD_FIELDS)
            if not card_is_public(key[5]):
                continue
            if key in by_key:
                raise ValueError("Duplicate production catalog identity")
            by_key[key] = r["id"]
        def rows(sql,params=()):
            return conn.execute(sql,params).fetchall()
        def one(sql,params=()):
            return conn.execute(sql,params).fetchone()
        for entry in index:
            key = identity(entry.get(k) for k in SITE_FIELDS)
            if key in seen or key not in by_key:
                raise ValueError("Website catalog identity is not uniquely matched")
            seen.add(key)
            url = entry["url"]
            if not re.fullmatch(r"/cards/[a-z0-9-]+/[a-z0-9-]+-[a-f0-9]{12}/",url):
                raise ValueError("Invalid card path")
            page = (PUBLIC/url.strip("/")/"index.html").resolve()
            if not page.is_relative_to((PUBLIC/"cards").resolve()) or not page.is_file():
                raise ValueError("Missing card page")
            original = page.read_text(encoding="utf-8")
            if len(MARKER.findall(original)) != 1:
                raise ValueError(f"Expected exactly one valuation slot: {url}")
            v = valuation(rows,one,by_key[key],"Near Mint",now)
            amount = v["display_value"]
            for field in VALUE_FIELDS:
                entry.pop(field,None)
            if amount is None:
                markup = '<p class="catalog-market-value">Market value: insufficient data.</p>'
                counts["unpriced"] += 1
            else:
                if type(amount) is not int or amount <= 0 or v["value_kind"] not in ("sales","reference") or v.get("market_source") == "kx_test":
                    raise ValueError("Invalid or non-public valuation")
                label = source_label(v)
                kind = v["value_kind"]
                entry.update(market_value_cents=amount, market_value_kind=kind, market_value_source=label, market_value_as_of=as_of)
                price = f"${amount/100:,.2f}"
                details = f"USD · Near Mint · Raw · {label} · Value calculated as of {as_of}"
                markup = f'<p class="catalog-market-value">Market value: <strong title="{html.escape(details,quote=True)}">{price}</strong></p>'
                counts[kind] += 1
                franchise_counts[key[0]] += 1
            updated = MARKER.sub(lambda m: markup, original)
            if updated != original:
                plan.append((page,updated))
        if seen != set(by_key):
            raise ValueError("Public catalog does not exactly match visible production records")
    plan.extend(collection_plan(index))
    print(json.dumps({"mode":"apply" if args.apply else "preview", "catalog":len(index), "counts":dict(counts),"priced_by_franchise":dict(franchise_counts),"changed_pages":len(plan)},sort_keys=True))
    if args.apply:
        for page,updated in plan:
            with page.open("w",encoding="utf-8",newline="") as stream: stream.write(updated)
        with index_path.open("w",encoding="utf-8",newline="") as stream: stream.write(json.dumps(index,ensure_ascii=False,separators=(",",":")))
        # Verify every written HTML slot and the exact JSON values; no other files touched.
        for page,updated in plan:
            if page.read_text(encoding="utf-8") != updated:
                raise ValueError("Written page does not match verified plan")
        if json.loads(index_path.read_text(encoding="utf-8")) != index:
            raise ValueError("Written catalog does not match verified plan")
        # Regenerate set checklists from the verified public aggregate index.
        from extend_discovery import apply as update_set_discovery
        update_set_discovery(PUBLIC)
        print("PASS: all card pages and public index verified")
if __name__ == "__main__":
    main()
