#!/usr/bin/env python3
"""ZyraDesign carousel renderer (IG + FB, 1080x1350 per slide).

Usage: python3 carousel.py slides.json outdir   (run `npm install` in this folder first, for the Outfit font)
Outputs slide-01.jpg ... slide-NN.jpg. Slide fields: kicker, headline[], hsize (m|l), big, sub,
items[{icon,text,small}] (icon "num" = numbered step), bars[{label,v,val,hot}], cta, source,
illustration (key of ILLUS), seed, top, bottom, align.
Slide 1 = hook with the mascot, last slide = CTA question + www pill, others show "PREJDETE DAL".
"""
import json, sys, pathlib, subprocess, shutil
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import build as B
from PIL import Image

A = B.ACCENT
W5 = 'stroke="#fff" stroke-linecap="round" stroke-linejoin="round"'

# --- extra icons (line, white, in circle) ---
_I = 'viewBox="0 0 48 48" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"'
ICONS = dict(B.ICONS)
ICONS.update({
    "image": f'<svg {_I}><circle cx="24" cy="24" r="20"/><rect x="14" y="16" width="20" height="16" rx="2"/><path d="M15 30l6-6 4 4 3-3 5 5"/><circle cx="29" cy="21" r="1.6" fill="#fff"/></svg>',
    "code": f'<svg {_I}><circle cx="24" cy="24" r="20"/><path d="M19 18l-6 6 6 6M29 18l6 6-6 6"/></svg>',
    "lazy": f'<svg {_I}><circle cx="24" cy="24" r="20"/><path d="M24 14v14M18 23l6 6 6-6M16 34h16"/></svg>',
    "trash": f'<svg {_I}><circle cx="24" cy="24" r="20"/><path d="M16 18h16M21 18v-3h6v3M18 18l1 15h10l1-15"/></svg>',
    "chart": f'<svg {_I}><circle cx="24" cy="24" r="20"/><path d="M15 33h18M18 33v-6M24 33v-11M30 33v-15"/></svg>',
})
def num_icon(n):
    return (f'<svg viewBox="0 0 48 48"><circle cx="24" cy="24" r="20" fill="none" stroke="{A}" stroke-width="3"/>'
            f'<text x="24" y="31.5" text-anchor="middle" font-family="Outfit" font-weight="800" font-size="21" fill="#fff">{n}</text></svg>')

# --- mascot scene: character shocked next to a scale with a laptop showing "2 MB+" ---
SCALE = f"""<svg viewBox="0 0 460 280" xmlns="http://www.w3.org/2000/svg">
  <defs><clipPath id="hc"><circle cx="120" cy="72" r="38"/></clipPath></defs>
  <ellipse cx="120" cy="262" rx="74" ry="9" fill="#000" opacity=".6"/>
  <ellipse cx="350" cy="262" rx="100" ry="9" fill="#000" opacity=".55"/>
  <!-- legs + shoes (leaning back a bit) -->
  <path d="M108 202l-6 50M134 202l4 50" stroke="#fff" stroke-width="7" stroke-linecap="round"/>
  <path d="M88 254h18M134 254h22" stroke="#fff" stroke-width="10" stroke-linecap="round"/>
  <!-- torso -->
  <rect x="82" y="116" width="76" height="90" rx="26" fill="#1e1e1e" stroke="#fff" stroke-width="5"/>
  <path d="M120 124v44" stroke="{A}" stroke-width="4" stroke-linecap="round"/>
  <!-- left arm up, hand on top of head (elbow out) -->
  <path d="M88 136L56 104L76 42" fill="none" stroke="#fff" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>
  <!-- scale -->
  <rect x="262" y="214" width="176" height="40" rx="12" fill="#1b1b1b" stroke="#fff" stroke-width="4"/>
  <rect x="306" y="222" width="88" height="24" rx="5" fill="{A}"/>
  <text x="350" y="240.5" text-anchor="middle" font-family="Outfit" font-weight="800" font-size="18" fill="#fff">2 MB+</text>
  <rect x="270" y="206" width="160" height="10" rx="4" fill="#2a2a2a" stroke="#fff" stroke-width="3"/>
  <!-- laptop on the scale -->
  <path d="M284 204h132l-10 -8h-112z" fill="#1b1b1b" stroke="#fff" stroke-width="4" stroke-linejoin="round"/>
  <rect x="298" y="120" width="104" height="74" rx="6" fill="#1b1b1b" stroke="#fff" stroke-width="4"/>
  <rect x="308" y="130" width="84" height="12" rx="2" fill="{A}"/>
  <rect x="308" y="148" width="40" height="36" rx="2" fill="none" stroke="#fff" stroke-width="2.5" opacity=".7"/>
  <path d="M356 152h36M356 162h30M356 172h34" stroke="#fff" stroke-width="2.5" stroke-linecap="round" opacity=".55"/>
  <!-- strain marks above the laptop -->
  <path d="M318 104l-6 -12M350 100v-14M382 104l6 -12" stroke="{A}" stroke-width="4" stroke-linecap="round"/>
  <!-- right arm pointing to the display, with elbow -->
  <path d="M156 140L200 176L262 200" fill="none" stroke="#fff" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>
  <circle cx="268" cy="202" r="9" fill="#fff"/>
  <!-- head -->
  <circle cx="120" cy="72" r="38" fill="#1e1e1e"/>
  <g clip-path="url(#hc)"><path d="M78 32h90v26q-26 -12 -56 -2q-18 6 -34 4z" fill="#fff"/></g>
  <circle cx="120" cy="72" r="38" fill="none" stroke="#fff" stroke-width="5"/>
  <circle cx="78" cy="40" r="10" fill="#fff"/>
  <path d="M128 60l10 -5M146 55l10 5" stroke="#fff" stroke-width="4" stroke-linecap="round"/>
  <circle cx="134" cy="72" r="5" fill="#fff"/><circle cx="150" cy="72" r="5" fill="#fff"/>
  <ellipse cx="142" cy="92" rx="6" ry="7" fill="none" stroke="#fff" stroke-width="4"/>
  <!-- sweat drop -->
  <path d="M168 50q6 10 0 14q-6 -4 0 -14z" fill="#fff" opacity=".85"/>
</svg>"""
ILLUS = {"scale": SCALE}

def items_html(items):
    out = []
    for k, it in enumerate(items, 1):
        ic = num_icon(k) if it.get("icon") == "num" else ICONS[it.get("icon", "dot")]
        txt = it["text"] + (f'<small>{it["small"]}</small>' if it.get("small") else "")
        out.append(f'<div class="item"><span class="ic">{ic}</span><span class="tx">{txt}</span></div>')
    return "".join(out)

def bars_html(bars):
    mx = max(b["v"] for b in bars)
    return '<div class="bars">' + "".join(
        f'<div class="bar"><div class="bl">{b["label"]}</div><div class="bt"><div class="bf{" hot" if b.get("hot") else ""}" style="width:{b["v"]/mx*100:.1f}%"></div></div><div class="bv">{b["val"]}</div></div>'
        for b in bars) + "</div>"

def slide_html(s, i, n, fw, fh):
    k = fw / 1080
    px = lambda v: f"{round(v*k)}px"
    last = i == n
    illus = f'<div class="illus">{ILLUS[s["illustration"]]}</div>' if s.get("illustration") else ""
    kicker = f'<div class="kicker">{s["kicker"]}</div>' if s.get("kicker") else ""
    big = f'<div class="big">{s["big"]}</div>' if s.get("big") else ""
    head = f'<h1 class="{s.get("hsize","")}">{"<br>".join(s["headline"])}</h1>' if s.get("headline") else ""
    sub = f'<div class="sub">{s["sub"]}</div>' if s.get("sub") else ""
    items = f'<div class="items">{items_html(s["items"])}</div>' if s.get("items") else ""
    bars = bars_html(s["bars"]) if s.get("bars") else ""
    src = f'<div class="src">Zdroj: {s["source"]}</div>' if s.get("source") else ""
    cta = f'<div class="cta">{s["cta"]}</div>' if s.get("cta") else ""
    foot = ('<div class="pill"><b>ZD</b><span></span>www.zyradesign.cz</div>' if last
            else f'<div class="next">PŘEJDĚTE DÁL <svg viewBox="0 0 40 20" width="{px(46)}" height="{px(23)}"><path d="M2 10h34M28 3l8 7-8 7" fill="none" stroke="{A}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/></svg></div>')
    mesh_h = 400 if i == 1 else 300
    css = f"""{B.font_faces()}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:{fw}px;height:{fh}px}}
body{{background:{B.BG};color:#fff;font-family:'Outfit',sans-serif;position:relative;overflow:hidden}}
.mesh{{position:absolute;left:0;bottom:0;width:{fw}px;height:{px(mesh_h)}}}
.top{{position:absolute;top:{px(48)};left:{px(70)};right:{px(70)};display:flex;justify-content:space-between;align-items:center}}
.brand{{font-size:{px(40)};line-height:1}} .brand b{{font-weight:800}} .brand i{{font-style:normal;font-weight:300}}
.count{{font-size:{px(26)};font-weight:700;letter-spacing:.12em;color:rgba(255,255,255,.55)}} .count b{{color:{A}}}
.main{{position:absolute;left:{px(80)};right:{px(80)};top:{px(s.get("top",130))};bottom:{px(s.get("bottom",230))};display:flex;flex-direction:column;justify-content:center;text-align:{s.get("align","left")}}}
.illus{{width:{px(680)};margin:0 auto {px(26)}}} .illus svg{{width:100%;height:auto;display:block;overflow:visible}}
.kicker{{font-size:{px(28)};font-weight:700;letter-spacing:.22em;color:{A};margin-bottom:{px(26)}}}
h1{{font-size:{px(84)};line-height:1.05;font-weight:800;text-transform:uppercase}} h1.m{{font-size:{px(70)}}} h1.l{{font-size:{px(96)}}}
h1 em,.sub em,.tx em{{font-style:normal;color:{A}}}
.big{{font-size:{px(230)};line-height:.9;font-weight:800;color:{A};letter-spacing:-.02em;margin-bottom:{px(20)}}}
.sub{{font-size:{px(42)};line-height:1.3;font-weight:500;margin-top:{px(28)};color:rgba(255,255,255,.92)}}
.items{{margin-top:{px(48)};display:flex;flex-direction:column;gap:{px(34)}}}
.item{{display:flex;align-items:center;gap:{px(26)};font-size:{px(44)};font-weight:500;line-height:1.2}}
.item small{{display:block;font-size:{px(31)};font-weight:300;color:rgba(255,255,255,.7);margin-top:{px(6)}}}
.ic{{width:{px(70)};height:{px(70)};flex:none}} .ic svg{{width:100%;height:100%;display:block}}
.bars{{margin-top:{px(60)};display:flex;flex-direction:column;gap:{px(34)}}}
.bar{{display:grid;grid-template-columns:{px(120)} 1fr {px(210)};align-items:center;gap:{px(22)}}}
.bl{{font-size:{px(40)};font-weight:700}} .bv{{font-size:{px(40)};font-weight:800;text-align:right}}
.bt{{height:{px(70)};border-radius:{px(12)};background:rgba(255,255,255,.07)}}
.bf{{height:100%;border-radius:{px(12)};background:rgba(255,255,255,.55)}} .bf.hot{{background:{A};box-shadow:0 0 30px rgba(212,25,74,.5)}}
.src{{margin-top:{px(44)};font-size:{px(24)};color:rgba(255,255,255,.55);font-weight:300}}
.cta{{margin-top:{px(50)};font-size:{px(40)};font-weight:700;line-height:1.3}}
.next{{position:absolute;left:{px(80)};bottom:{px(64)};font-size:{px(28)};font-weight:700;letter-spacing:.18em;display:flex;align-items:center;gap:{px(14)};text-shadow:0 2px 10px #000}}
.pill{{position:absolute;left:50%;transform:translateX(-50%);bottom:{px(60)};display:flex;align-items:center;gap:{px(18)};padding:{px(16)} {px(34)};border-radius:999px;
 background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.25);backdrop-filter:blur(8px);font-size:{px(30)};font-weight:500;white-space:nowrap}}
.pill b{{font-weight:800}} .pill span{{width:2px;height:{px(30)};background:rgba(255,255,255,.4)}}
.badge{{position:absolute;right:{px(40)};bottom:{px(40)};width:{px(96)};height:{px(96)};border-radius:50%;
 background:radial-gradient(circle at 30% 25%,#3a2a33,#141014);border:2px solid rgba(255,255,255,.28);display:flex;align-items:center;justify-content:center;box-shadow:0 0 24px rgba(200,23,63,.35)}}
.badge img{{width:60%;display:block}}
"""
    return f"""<!DOCTYPE html><html lang="cs"><head><meta charset="utf-8"><style>{css}</style></head><body>
<div class="mesh">{B.mesh_svg(fw, round(mesh_h*k), seed=s.get('seed', 7+i))}</div>
<div class="top"><div class="brand"><b>ZYRA</b><i>DESIGN</i></div><div class="count"><b>{i:02d}</b> / {n:02d}</div></div>
<div class="main">{illus}{kicker}{big}{head}{sub}{bars}{items}{cta}{src}</div>
{foot}
<div class="badge"><img src="file://{B.LOGO}"></div></body></html>"""

def shot(html, out, w, h):
    page = out.with_suffix(".html"); page.write_text(html, encoding="utf-8")
    png = out.with_suffix(".png")
    subprocess.run([shutil.which("google-chrome"), "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                    "--allow-file-access-from-files", "--force-device-scale-factor=1", f"--window-size={w},{h}",
                    f"--screenshot={png}", f"file://{page}"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    Image.open(png).convert("RGB").save(out.with_suffix(".jpg"), quality=92)
    page.unlink(); png.unlink()

if __name__ == "__main__":
    spec = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    out = pathlib.Path(sys.argv[2]).resolve(); out.mkdir(parents=True, exist_ok=True)
    slides = spec["slides"]; n = len(slides)
    for i, s in enumerate(slides, 1):
        shot(slide_html(s, i, n, 1080, 1350), out / f"slide-{i:02d}", 1080, 1350)
    if spec.get("linkedin_slide"):  # optional, normally LinkedIn gets a real screenshot instead
        s = slides[spec["linkedin_slide"] - 1]
        shot(slide_html(s, 1, 1, 1200, 1500).replace('<div class="count"><b>01</b> / 01</div>', ''), out / "linkedin", 1200, 1500)
    print("ok", list(out.iterdir()))
