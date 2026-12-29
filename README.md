# Kayou Exchange — public website

A standalone, responsive static download and contact page. No backend, dependencies, build step, database, credentials or connection to the mobile app's servers. The KX logo is a temporary brand mark. Contact opens the visitor's email client at support@kayouexchange.com.

## Local preview (Windows PowerShell)

From the extracted project root:

```powershell
python -m http.server 8000 --directory public
```

Open http://localhost:8000. Press Ctrl+C to stop the server.

## GitHub

Create an empty repository named `kayouexchange-web` at https://github.com/new (private is fine; do not initialize it with a README). From the extracted project root:

```powershell
git init
git add .
git commit -m "Initial Kayou Exchange website"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/kayouexchange-web.git
git push -u origin main
```

Replace YOUR_USERNAME with your GitHub username. Alternatively, use GitHub's upload files UI and upload the contents of this folder, preserving the public directory.

## Vercel deployment

Vercel Hobby is for personal/non-commercial use; use a suitable paid plan for a commercial marketplace website. See https://vercel.com/docs/plans/hobby.

1. Visit https://vercel.com/new, connect GitHub and import the repository.
2. Framework Preset: Other. Root Directory: repository root. Build and Install Commands: none (empty overrides). Output Directory: public. `vercel.json` sets these defaults.
3. Deploy and verify the generated vercel.app URL.
4. Open the project's Domains settings and add kayouexchange.com and www.kayouexchange.com. Select your preferred primary domain and redirect the other to it.
5. In GoDaddy DNS Management, set the @ A record and www CNAME to the exact values shown in Vercel. Replace conflicting website parking records only. If Vercel asks for a verification TXT record, add it without deleting existing TXT records.
6. Keep the GoDaddy nameservers and all existing mail records (MX, SPF, DKIM, DMARC, autodiscover, etc.) intact. If using another DNS host, edit records there instead. Verify HTTPS and test inbound/outbound support email after the DNS change.

## Free alternative: Cloudflare Pages

This same repository can be deployed with no changes. In Cloudflare Workers & Pages, select Pages and import an existing Git repository. Choose `main`, no framework, no build command, output directory `public`. Static asset requests are free and unlimited under current Pages pricing. Custom apex domains require Cloudflare nameservers; before switching, copy and verify ALL existing DNS records, including mail records. Alternatively, use a www subdomain via CNAME while keeping GoDaddy DNS and separately configure an apex redirect. Do not transfer your domain registration or cancel your email service.

Docs: https://developers.cloudflare.com/pages/get-started/git-integration/ and https://developers.cloudflare.com/pages/configuration/custom-domains/

## App launch and updates

Edit `public/config.js` with the actual Apple App Store and Google Play HTTPS listing URLs. Each link becomes active independently; an empty link stays in Coming Soon mode. Add the final published HTTPS privacy and terms URLs when ready. No policy text is supplied here because the app's actual practices must be reflected accurately.

```powershell
git add .
git commit -m "Update app download links"
git push
```

The connected hosting provider will deploy the new main branch commit. Do not store private API keys or credentials anywhere in the public website repository.

## WEB-01 public catalog
Static Vercel deployment remains unchanged. To refresh from your current database, run from this repository in PowerShell:

```powershell
python tools/export_catalog.py "C:\Users\Fluffy\Desktop\Kayou v2\backend\exchange-v02.db"
 git add .
 git commit -m "WEB-01 public catalog and SEO"
 git push origin main
```
The exporter reads only seven explicitly allowed catalog fields, never user records, image URLs or prices. Initial catalog is from an older supplied database snapshot; refresh before deployment. Review catalog accuracy and publication rights. No images or price estimates are published until rights and reliable data are established. Spanish landing and guide are included; catalog data remains in original language. No waitlist storage or backend connection. After deployment submit https://kayouexchange.com/sitemap.xml in Google Search Console. Store URLs remain configured in public/config.js.

## WEB-02 visual catalog
Run `python tools/export_catalog.py "C:\Users\Fluffy\Desktop\Kayou v2\backend\exchange-v02.db"` before deploying. The exporter automatically copies referenced public artwork from the database's sibling `catalog_art` directory; override with `--art-dir` if necessary. HTTPS image references remain external. Publish only images you have permission to display; external hosts may reject requests. Missing artwork displays a neutral fallback. Check repository size and Vercel limits before pushing copied artwork. No user records are exported.

## Public market values

After regenerating the static catalog, run tools/publish_valuations.py from this checkout with the same installed Python as Kayou v2. Preview without flags, then use --apply after the import is verified. It reads the production catalog only, matches the complete card identity, uses the app's Near Mint raw valuation, and exports only the aggregate amount, source category, date and kind. It does not publish test sales, raw sold listings, account records, or private identifiers. Commit reviewed changes to card pages and catalog.json for deployment.


### Temporary catalog visibility
Only English-edition cards are published. The full production catalog is retained. The shared policy in `tools/catalog_visibility.py` controls future exports and valuation publication. When authorized to restore Chinese editions, add Chinese to the policy, then run the catalog exporter with its usual full database and authorized art source plus `--canonical-index` pointing to the saved pre-filter catalog.json (or the full index from commit 525cecbb0), then refresh valuations. Verify the canonical URLs, card counts, and deployed images before publishing. Website interface language translations are unchanged.

## Organic search discovery
The exporter reapplies tools/improve_discovery.py to the public catalog. Run it independently to update franchise titles, descriptions, set-filter links, price and digital-binder guides, and the sitemap. It never modifies catalog.json or individual card pages. The mobile app remains marked as coming soon until its release.

## Set-level search discovery
The catalog exporter and valuation publisher rebuild tools/extend_discovery.py. It creates an exact set directory and set checklist pages using existing card tiles, adds card-specific metadata, images and breadcrumbs, and refreshes set price counts when valuations are published. It keeps existing card canonical URLs, share routes, artwork, raw valuations, deep links and checkout rewrites unchanged. Run independently from the existing published JSON if needed.

## Collector-first site presentation
The set SEO generator finishes with tools/polish_discovery.py to keep the original compact browsing experience. It consolidates guides, preserves artwork-led collection tiles and keeps SEO metadata and canonical URLs intact. It is safe to run after any catalog refresh; it does not modify card data or prices.
