#!/usr/bin/env python3
"""ZyraDesign reel renderer (9:16, 1080x1920, 30 fps, H.264 + AAC).

Usage: python3 reel.py outdir
Scenes are written in HTML/CSS (same look as build.py), driven frame by frame
by a JS function render(t); frames are captured with headless Chrome (Playwright),
audio is synthesised with numpy (no licensed music), ffmpeg muxes the MP4.
"""
import sys, pathlib, subprocess, wave, math
import numpy as np
from build import font_faces, LOGO, BG, ACCENT, CRIMSON

W, H, FPS = 1080, 1920, 30
# Timing (seconds). With a voiceover the scenes are laid out around the spoken lines.
T = dict(dur=30.0, s1=[0, 3.5], s2=[3.5, 9.3], s3=[9.3, 15.6], s4=[15.6, 21.6], s5=[21.6, 30.5],
         c0=9.6, q=[17.48, 18.72, 19.89], s5parts=[21.9, 23.0, 24.9, 26.3])
DUR = T["dur"]
# voiceover clips: (source start, source end, placed at) in take1.mp3
VO = [(0.0, 2.9, 0.3), (4.0, 9.3, 3.7), (9.75, 10.6, 14.6), (11.5, 17.1, 15.8), (17.9, 24.85, 21.9)]
A = ACCENT

# --- mascot holding a stopwatch (new scene, needle rotates via #needle) ---
MASCOT = f"""<svg viewBox="0 0 460 270" xmlns="http://www.w3.org/2000/svg">
<defs><clipPath id="hc"><circle cx="140" cy="70" r="38"/></clipPath></defs>
<g transform="translate(40 0)">
  <ellipse cx="140" cy="258" rx="78" ry="9" fill="#000" opacity=".6"/>
  <path d="M126 200v48M154 200v48" stroke="#fff" stroke-width="7" stroke-linecap="round"/>
  <path d="M114 250h18M148 250h22" stroke="#fff" stroke-width="10" stroke-linecap="round"/>
  <rect x="102" y="114" width="76" height="90" rx="26" fill="#1e1e1e" stroke="#fff" stroke-width="5"/>
  <path d="M140 122v44" stroke="{A}" stroke-width="4" stroke-linecap="round"/>
  <path d="M106 136q-24 20 -4 42" fill="none" stroke="#fff" stroke-width="7" stroke-linecap="round"/>
  <!-- stopwatch -->
  <rect x="294" y="44" width="16" height="14" rx="3" fill="{A}"/>
  <rect x="288" y="38" width="28" height="9" rx="4" fill="{A}"/>
  <path d="M332 62l9 -9" stroke="{A}" stroke-width="7" stroke-linecap="round"/>
  <circle cx="302" cy="100" r="40" fill="#1b1b1b" stroke="{A}" stroke-width="8"/>
  <g stroke="#fff" stroke-width="3" stroke-linecap="round" opacity=".7">
    <path d="M302 68v7M302 125v7M270 100h7M327 100h7"/></g>
  <g id="needle"><path d="M302 100V74" stroke="#fff" stroke-width="5" stroke-linecap="round"/></g>
  <circle cx="302" cy="100" r="5" fill="#fff"/>
  <!-- arm with elbow, round hand on the watch's left edge -->
  <path d="M176 138L214 118L252 108" fill="none" stroke="#fff" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>
  <circle cx="262" cy="108" r="10" fill="#fff"/>
  <!-- head -->
  <circle cx="140" cy="70" r="38" fill="#1e1e1e"/>
  <g clip-path="url(#hc)"><path d="M98 30h90v26q-26 -12 -56 -2q-18 6 -34 4z" fill="#fff"/></g>
  <circle cx="140" cy="70" r="38" fill="none" stroke="#fff" stroke-width="5"/>
  <path d="M147 60l10 -3M162 57l9 3" stroke="#fff" stroke-width="4" stroke-linecap="round"/>
  <circle cx="154" cy="72" r="4.5" fill="#fff"/><circle cx="168" cy="72" r="4.5" fill="#fff"/>
  <ellipse cx="159" cy="91" rx="5" ry="6" fill="none" stroke="#fff" stroke-width="4"/>
</g></svg>"""

BROWSER = f"""<svg viewBox="0 0 520 340" xmlns="http://www.w3.org/2000/svg" fill="none" stroke-linecap="round">
  <rect x="6" y="6" width="508" height="328" rx="22" fill="#1b1b1b" stroke="#fff" stroke-width="5"/>
  <path d="M6 58h508" stroke="#fff" stroke-width="4"/>
  <circle cx="38" cy="32" r="7" fill="{A}"/><circle cx="62" cy="32" r="7" fill="#fff" opacity=".5"/><circle cx="86" cy="32" r="7" fill="#fff" opacity=".5"/>
  <rect x="118" y="22" width="250" height="20" rx="10" stroke="#fff" stroke-width="3" opacity=".5"/>
  <path d="M46 112h260" stroke="#fff" stroke-width="16" opacity=".9"/>
  <path d="M46 150h200" stroke="#fff" stroke-width="16" opacity=".9"/>
  <path d="M46 196h330M46 222h290" stroke="#fff" stroke-width="7" opacity=".4"/>
  <rect x="46" y="256" width="150" height="46" rx="23" fill="{A}"/>
  <rect x="350" y="96" width="126" height="126" rx="16" stroke="#fff" stroke-width="4" opacity=".5"/>
  <path d="M362 208l34 -40 26 28 18 -18 24 30" stroke="#fff" stroke-width="4" opacity=".5"/>
  <!-- eye: someone is looking -->
  <g transform="translate(410 282)">
    <circle r="40" fill="#111" stroke="{A}" stroke-width="5"/>
    <path d="M-24 0q24 -22 48 0q-24 22 -48 0z" stroke="#fff" stroke-width="4"/>
    <circle r="8" fill="#fff"/>
  </g>
</svg>"""

ICQ = {
    "box": '<path d="M10 18l14-8 14 8v14l-14 8-14-8z M10 18l14 8 14-8 M24 26v14"/>',
    "user": '<circle cx="24" cy="17" r="7"/><path d="M11 39c2-8 7-11 13-11s11 3 13 11"/>',
    "arrow": '<path d="M12 24h22M26 15l9 9-9 9"/>',
}
def qicon(k):
    return (f'<svg viewBox="0 0 48 48" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" '
            f'stroke-linejoin="round"><circle cx="24" cy="24" r="22" stroke="{A}"/>{ICQ[k]}</svg>')

PAGE = f"""<!DOCTYPE html><html lang="cs"><head><meta charset="utf-8"><style>
{font_faces()}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:{W}px;height:{H}px;background:{BG};overflow:hidden}}
body{{color:#fff;font-family:'Outfit',sans-serif;position:relative}}
canvas{{position:absolute;left:0;bottom:0}}
.top{{position:absolute;top:150px;left:0;right:0;text-align:center}}
.brand{{font-size:62px;line-height:1}} .brand b{{font-weight:800}} .brand i{{font-style:normal;font-weight:300}}
.tag{{font-size:27px;font-weight:500;margin-top:10px;letter-spacing:.02em}}
.sc{{position:absolute;left:90px;right:90px;top:330px;text-align:center;opacity:0}}
.kicker{{font-size:32px;font-weight:700;letter-spacing:.22em;color:{A};margin-bottom:34px}}
h1{{font-size:92px;line-height:1.04;font-weight:800;text-transform:uppercase}}
h1 em,h2 em{{font-style:normal;color:{A}}}
h2{{font-size:70px;line-height:1.08;font-weight:800;text-transform:uppercase}}
.sub{{font-size:46px;line-height:1.3;font-weight:500;margin-top:40px}}
.ill{{width:680px;margin:0 auto 40px}} .ill svg{{width:100%;height:auto;display:block;overflow:visible}}
.win{{width:800px;margin:10px auto 50px}} .win svg{{width:100%;height:auto;display:block}}
.ring{{position:relative;width:640px;height:640px;margin:40px auto 0}}
.ring svg{{position:absolute;inset:0;width:100%;height:100%}}
.num{{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font-size:330px;font-weight:800;line-height:1}}
.q{{display:flex;align-items:center;gap:32px;font-size:62px;font-weight:700;margin:0 auto 44px;width:fit-content;opacity:0}}
.q .ic{{width:104px;height:104px;flex:none}} .q svg{{width:100%;height:100%;display:block}}
.pill{{display:inline-flex;align-items:center;gap:22px;margin-top:70px;padding:22px 44px;border-radius:999px;
 background:rgba(255,255,255,.07);border:2px solid rgba(255,255,255,.25);font-size:40px;font-weight:500;backdrop-filter:blur(8px)}}
.pill b{{font-weight:800;color:{A}}} .pill span.sep{{opacity:.4}}
.flash{{position:absolute;inset:0;background:{A};opacity:0}}
</style></head><body>
<canvas id="mesh" width="{W}" height="760"></canvas>
<div class="flash" id="flash"></div>
<div class="top"><div class="brand"><b>ZYRA</b><i>DESIGN</i></div><div class="tag">Tvorba webů na míru</div></div>

<div class="sc" id="s1"><div class="ill">{MASCOT}</div><div class="kicker">TEST NA MINUTU</div>
 <h1>Pochopí cizí<br>člověk váš web<br>za <em>5 vteřin?</em></h1></div>

<div class="sc" id="s2"><div class="kicker">KROK 1</div><div class="win">{BROWSER}</div>
 <h2>Ukažte svůj web<br><em>někomu, kdo<br>ho nezná</em></h2>
 <div class="sub">Jen na 5 vteřin. Pak ho schovejte.</div></div>

<div class="sc" id="s3" style="top:420px"><div class="kicker">TEĎ SE DÍVÁ</div>
 <div class="ring"><svg viewBox="0 0 640 640"><circle cx="320" cy="320" r="290" stroke="#2a2a2a" stroke-width="26" fill="none"/>
 <circle id="arc" cx="320" cy="320" r="290" stroke="{A}" stroke-width="26" fill="none" stroke-linecap="round"
  stroke-dasharray="1822" stroke-dashoffset="0" transform="rotate(-90 320 320)"/></svg>
 <div class="num" id="num">5</div></div></div>

<div class="sc" id="s4" style="top:400px"><div class="kicker">KROK 2</div><h2 style="margin-bottom:80px">Zeptejte se:</h2>
 <div class="q" id="q1"><span class="ic">{qicon('box')}</span>Co nabízíte?</div>
 <div class="q" id="q2"><span class="ic">{qicon('user')}</span>Pro koho to je?</div>
 <div class="q" id="q3"><span class="ic">{qicon('arrow')}</span>Co má udělat dál?</div></div>

<div class="sc" id="s5" style="top:470px"><div class="kicker p5">NEVÍ?</div>
 <h2 class="p5">Chyba není<br>v návštěvníkovi.</h2><h1 class="p5" style="margin-top:30px"><em>Je ve webu.</em></h1>
 <div class="p5"><div class="sub">Uložte si to a zkuste to ještě dnes.</div>
 <div class="pill"><img src="file://{LOGO}" style="height:46px"><span class="sep">|</span>www.zyradesign.cz</div></div></div>

<script>
const TT = __TIMING__; const S = {{s1:TT.s1, s2:TT.s2, s3:TT.s3, s4:TT.s4, s5:TT.s5}};
const ease = x => x<0?0:x>1?1:1-Math.pow(1-x,3);
function vis(el,a,b,t){{ // fade/slide in 0.45s, out 0.35s
  const i = ease((t-a)/0.45), o = (b>=TT.dur)?1:1-ease((t-(b-0.35))/0.35);
  const v = Math.min(i,o); el.style.opacity = v;
  el.style.transform = `translateY(${{(1-i)*60 - (1-o)*40}}px)`;
}}
// crimson wireframe terrain, animated phase
function mesh(t){{
  const c = document.getElementById('mesh'), g = c.getContext('2d'), w=c.width, h=c.height;
  g.clearRect(0,0,w,h); const rows=34, cols=60, amp=.30, ph=[1.3,4.1,2.7];
  const P=[]; for(let i=0;i<=rows;i++){{ const v=i/rows; P.push([]);
    for(let j=0;j<=cols;j++){{ const u=j/cols, persp=.55+.9*v;
      const hh=Math.sin(u*5.1+ph[0]+v*2.0+t*.35)*.5+Math.sin(u*9.3+ph[1]-v*3.1-t*.22)*.3+Math.sin(u*2.2+ph[2]+v*4.0+t*.18)*.6;
      P[i].push([w/2+(u-.5)*w*1.5*persp, h*(.24+.62*Math.pow(v,1.25)) - hh*h*amp*(.35+.9*v)]); }} }}
  const grad=g.createLinearGradient(0,0,0,h); grad.addColorStop(0,'rgba(200,23,63,0)');
  grad.addColorStop(.45,'rgba(200,23,63,.85)'); grad.addColorStop(1,'rgba(200,23,63,1)');
  g.strokeStyle=grad; g.lineWidth=1.2; g.beginPath();
  for(let i=0;i<=rows;i++){{ g.moveTo(...P[i][0]); for(let j=1;j<=cols;j++) g.lineTo(...P[i][j]); }}
  for(let j=0;j<=cols;j++){{ g.moveTo(...P[0][j]); for(let i=1;i<=rows;i++) g.lineTo(...P[i][j]); }}
  g.stroke();
}}
window.render = function(t){{
  mesh(t);
  for (const k in S) vis(document.getElementById(k), S[k][0], S[k][1], t);
  document.getElementById('needle').setAttribute('transform', `rotate(${{(t*120)%360}} 302 100)`);
  // countdown 5..1 from 7.9 to 12.9
  const c0=TT.c0, el=(t-c0); const n = Math.max(1, 5-Math.floor(Math.max(0,el)));
  const num=document.getElementById('num');
  if (el>=5){{ num.textContent='ČAS!'; num.style.fontSize='190px'; num.style.color='{A}'; }}
  else {{ num.textContent=n; num.style.fontSize='330px'; num.style.color='#fff';
    const f=el-Math.floor(el); num.style.transform=`scale(${{el<0?1:1+0.18*Math.max(0,1-f*4)}})`; }}
  document.getElementById('arc').setAttribute('stroke-dashoffset', 1822*Math.min(1,Math.max(0,el/5)));
  const tf=TT.c0+5; const fl = (t>=tf&&t<tf+.4)? .18*(1-(t-tf)/.4) : 0; document.getElementById('flash').style.opacity=fl;
  [['q1',TT.q[0]],['q2',TT.q[1]],['q3',TT.q[2]]].forEach(([id,a])=>{{ const e=document.getElementById(id), v=ease((t-a)/.4);
    e.style.opacity=v; e.style.transform=`translateX(${{(1-v)*-80}}px)`; }});
  document.querySelectorAll('.p5').forEach((e,k)=>{{ const v=ease((t-TT.s5parts[k])/.4);
    e.style.opacity=v; e.style.transform=`translateY(${{(1-v)*30}}px)`; }});
}};
</script></body></html>"""


import json as _json
PAGE = PAGE.replace("__TIMING__", _json.dumps(T))


def audio(path, vo=None):
    sr = 48000
    t = np.arange(int(sr * DUR)) / sr
    out = np.zeros_like(t)
    # soft pad: Am - F - C - G, each 6 s, gentle detuned sines
    chords = [[220, 261.63, 329.63], [174.61, 220, 261.63], [196, 261.63, 329.63], [196, 246.94, 293.66]]
    for k, ch in enumerate(chords):
        a, b = k * 6, k * 6 + 6
        seg = (t >= a) & (t < b + 1.5)
        env = np.clip((t - a) / 1.2, 0, 1) * np.clip((b + 1.5 - t) / 1.5, 0, 1)
        for f in ch:
            out += seg * env * 0.05 * (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 1.003 * t))
    # low pulse every beat (100 bpm), quiet
    for bt in np.arange(0.6, DUR - 0.5, 0.6):
        i = (t >= bt) & (t < bt + 0.25)
        out[i] += 0.12 * np.sin(2 * np.pi * 55 * (t[i] - bt)) * np.exp(-(t[i] - bt) * 18)
    # countdown ticks (7.9..11.9) and a bell at 12.9
    for tk in [T['c0'] + k for k in range(5)]:
        i = (t >= tk) & (t < tk + 0.08)
        out[i] += 0.35 * np.sin(2 * np.pi * 1800 * (t[i] - tk)) * np.exp(-(t[i] - tk) * 70)
    tb = T['c0'] + 5
    i = (t >= tb) & (t < tb + 2)
    for f, g in [(880, .25), (1320, .12), (1760, .06)]:
        out[i] += g * np.sin(2 * np.pi * f * (t[i] - tb)) * np.exp(-(t[i] - tb) * 2.5)
    # whooshes at scene changes (filtered noise)
    rng = np.random.default_rng(3)
    for s in [T['s2'][0], T['s3'][0], T['s4'][0], T['s5'][0]]:
        n = int(sr * 0.5); nz = rng.standard_normal(n)
        nz = np.convolve(nz, np.ones(40) / 40, mode="same")
        env = np.sin(np.linspace(0, np.pi, n)) ** 2
        a = int((s - 0.3) * sr); out[a:a + n] += 0.5 * nz * env
    out *= np.clip((DUR - t) / 1.5, 0, 1)
    out = out / max(1e-9, np.max(np.abs(out))) * 0.8
    if vo is not None:
        # voice track (mono float, same sr), bed ducked to ~30 % under speech
        v = np.zeros_like(out)
        for a, b, at in VO:
            seg = vo[int(a * sr):int(b * sr)]
            k = int(at * sr); seg = seg[:len(v) - k]
            fade = np.minimum(1, np.minimum(np.arange(len(seg)), np.arange(len(seg))[::-1]) / (0.02 * sr))
            v[k:k + len(seg)] += seg * fade
        env = np.convolve(np.abs(v), np.ones(int(.25 * sr)) / (.25 * sr), mode="same")
        duck = 1 - 0.7 * np.clip(env / (np.max(env) * .15 + 1e-9), 0, 1)
        v = v / max(1e-9, np.max(np.abs(v))) * 0.92
        out = out * 0.55 * duck + v
        out = out / max(1, np.max(np.abs(out)) / 0.97)
    pcm = (out * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(np.repeat(pcm[:, None], 2, axis=1).tobytes())


def main(outdir):
    from playwright.sync_api import sync_playwright
    outdir = pathlib.Path(outdir).resolve(); frames = outdir / "frames"
    frames.mkdir(parents=True, exist_ok=True)
    page_file = outdir / "reel.html"; page_file.write_text(PAGE, encoding="utf-8")
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome",
                              args=["--allow-file-access-from-files", "--no-sandbox"])
        pg = b.new_page(viewport={"width": W, "height": H})
        pg.goto(f"file://{page_file}"); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(500)
        n = int(DUR * FPS)
        for k in range(n):
            pg.evaluate(f"render({k / FPS})")
            pg.screenshot(path=str(frames / f"{k:04d}.jpg"), type="jpeg", quality=94)
        b.close()
    vo = None
    if len(sys.argv) > 2:  # voiceover file
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", sys.argv[2], "-ac", "1", "-ar", "48000", "-f", "s16le", "-"],
                             capture_output=True, check=True).stdout
        vo = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768
    audio(outdir / "audio.wav", vo)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(frames / "%04d.jpg"),
                    "-i", str(outdir / "audio.wav"), "-c:v", "libx264", "-preset", "veryfast", "-profile:v", "high",
                    "-pix_fmt", "yuv420p", "-b:v", "4500k", "-maxrate", "5000k", "-bufsize", "9000k",
                    "-g", "60", "-keyint_min", "60", "-sc_threshold", "0", "-c:a", "aac", "-b:a", "128k", "-ar", "48000",
                    "-shortest", "-movflags", "+faststart", str(outdir / "reel.mp4")], check=True)
    # cover frame for Instagram (title scene)
    subprocess.run(["cp", str(frames / "0045.jpg"), str(outdir / "cover.jpg")])
    print("done", outdir / "reel.mp4")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "reel_out")
