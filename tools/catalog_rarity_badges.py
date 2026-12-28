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
    return '/rarity-badges/'+tone+'-'+label.encode('utf-8').hex()+('-v2.png' if tone=='gold' else '.png')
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

def badge_png(tone,label,path):
    # Render the finish and text into one high-resolution image. Mobile forced
    # dark mode must not be able to recolor the text independently of its fill.
    from PIL import Image, ImageDraw, ImageFont, ImageColor
    from pathlib import Path
    import os
    scale=4; w=badge_width(label)*scale; h=21*scale
    if tone=='gold':
        stops=[(0,'#8f6c19'),(.16,'#d1ae42'),(.31,'#f3df96'),(.42,'#e9c64d'),(.64,'#cca32c'),(.79,'#a98424'),(1,'#dec05d')]
        line='#d3b451';ink='#211608'
    else:
        stops=[(0,'#2c2317'),(.5,'#1b1712'),(1,'#110f0d')]
        line='#8b6a39';ink='#e2c18a'
    stops=[(pos,ImageColor.getrgb(color)) for pos,color in stops]
    pixels=Image.new('RGBA',(w,h));d=ImageDraw.Draw(pixels)
    for y in range(h):
        t=y/(h-1)
        for (a,c1),(b,c2) in zip(stops,stops[1:]):
            if a<=t<=b:
                k=(t-a)/(b-a);delta=(1 if y%4==0 else -1 if y%4==2 else 0) if tone=='gold' else 0
                color=tuple(max(0,min(255,round(c1[i]+k*(c2[i]-c1[i])+delta))) for i in range(3))
                d.line((0,y,w-1,y),fill=color+(255,));break
    mask=Image.new('L',(w,h));md=ImageDraw.Draw(mask)
    md.rounded_rectangle((0,0,w-1,h-1),radius=5*scale,fill=255)
    pixels.putalpha(mask)
    d=ImageDraw.Draw(pixels)
    d.rounded_rectangle((scale//2,scale//2,w-1-scale//2,h-1-scale//2),radius=5*scale,outline=line,width=scale)
    fonts=[Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'/'arialbd.ttf',
           Path('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')]
    fontpath=next((p for p in fonts if p.is_file()),None)
    if fontpath is None:raise RuntimeError('A supported bold system font is required for rarity graphics')
    font=ImageFont.truetype(str(fontpath),round(10.5*scale))
    weight=1 if tone=='gold' else 0
    box=d.textbbox((0,0),label,font=font,stroke_width=weight)
    d.text(((w-(box[2]-box[0]))/2-box[0],(h-(box[3]-box[1]))/2-box[1]),label,fill=ink,font=font,stroke_width=weight,stroke_fill=ink)
    pixels.save(path,format='PNG',optimize=True)

def write_assets(entries, public):
    directory=public/'rarity-badges'
    directory.mkdir(exist_ok=True)
    used={}
    for x in entries:
        label=rarity_label(x.get('rarity')) or 'Unknown'
        tone=badge_tone(x.get('collection'),x.get('rarity'))
        filename=badge_path(tone,label).rsplit('/',1)[1]
        used[filename]=(tone,label)
    for filename,(tone,label) in used.items():
        badge_png(tone,label,directory/filename)
    return len(used)
