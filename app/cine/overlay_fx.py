"""v7.0 PREMIUM OVERLAY ENGINE – Nitish Rajput / Dhruv Rathee jaisi parat (layer) ASLI footage / photo ke UPAR.

Har overlay ek chhota, cinematic, 3D-motion animation hai jo transparent (alpha) PNG frames me banta hai
(headless Chrome, CSS 3D transforms) aur phir ffmpeg se shot ke upar ठीक us shabd ke time pe lagta hai.
Asli footage poori chamak ke saath peeche chalti rehti hai – kuch dhundhla / full-screen card nahi.

Types (spec["type"]):
  name     – insaan ka naam-tag (glass panel, red accent, letter reveal, 3D swing-in)
  year     – bada 3D saal (extruded metallic digits flip-in + mini timeline)
  date     – calendar chip (17 JUL 2026)
  counter  – number count-up (₹ 2,014 CRORE / 73% / 12 KM) + label
  place    – map pin drop + pulse rings + jagah ka naam
  label    – subject tag (PARLIAMENT / CONSTITUTION) – corner brackets + marker sweep
  stamp    – laal rubber-stamp slam (BANNED / INVALID / ARRESTED)

Labels hamesha ENGLISH (user ki maang). Captions ki jagah (neeche-beech) khaali rakhi jaati hai.

Use:
    R = OverlayRenderer(W, H, fps)
    clip = R.render(spec, dur, out_dir)       # -> dict(frames list, x, y) ya None
    R.close()
    composite(shot_mp4, [(clip, t_start)], W, H, enc_args)   # shot ke upar lagao
"""
import base64
import json
import os
import shutil
import socket
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path

try:
    from common import ASSETS, log
except Exception:                                  # standalone test
    ASSETS = Path(__file__).resolve().parents[2] / "assets"

    def log(msg, show=True):
        print(msg)

T_IN = 0.8          # entry animation (sec)
T_OUT = 0.38        # exit animation (sec)
HOLD_FPS = 12       # hold ke dauraan halki "saans" (breathing) motion ke frames


def _font_b64(name):
    p = ASSETS / "fonts" / name
    try:
        return base64.b64encode(p.read_bytes()).decode("ascii")
    except Exception:
        return ""


def _font_css():
    out = []
    for fam, fn in (("VGAnton", "Anton-Regular.ttf"), ("VGPopB", "Poppins-ExtraBold.ttf"),
                    ("VGPopS", "Poppins-SemiBold.ttf"), ("VGBebas", "BebasNeue-Regular.ttf")):
        b = _font_b64(fn)
        if b:
            out.append(f"@font-face{{font-family:'{fam}';src:url(data:font/ttf;base64,{b}) format('truetype');}}")
    return "\n".join(out)


# ------------------------------------------------------------------ layout zones (captions ko kabhi na dhakein)
def zones(W, H):
    """Return {zone: (x, y, w, h)} – capture rectangles. Captions short me ~0.70-0.82 H, long me ~0.64-0.76 H."""
    if W < H:   # 9:16 short
        return {
            "top": (0, int(H * 0.085), W, int(H * 0.34)),
            "low": (0, int(H * 0.47), W, int(H * 0.19)),
            "corner": (int(W * 0.50), int(H * 0.085), int(W * 0.50), int(H * 0.22)),
        }
    return {        # 16:9 long
        "top": (0, int(H * 0.06), W, int(H * 0.42)),
        "low": (0, int(H * 0.40), int(W * 0.62), int(H * 0.22)),
        "corner": (int(W * 0.66), int(H * 0.05), int(W * 0.34), int(H * 0.36)),
    }


ZONE_OF = {"name": "low", "label": "low", "place": "low", "year": "top", "counter": "top", "stamp": "top",
           "date": "corner"}


# ------------------------------------------------------------------ the HTML/JS motion library
_PAGE = r"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
__FONTS__
html,body{margin:0;padding:0;background:transparent;overflow:hidden;width:__W__px;height:__H__px}
#stage{position:absolute;left:0;top:0;width:__ZW__px;height:__ZH__px;perspective:1400px;perspective-origin:50% 40%}
.abs{position:absolute}
.panel{background:linear-gradient(100deg,rgba(9,11,17,.94) 0%,rgba(12,15,24,.88) 60%,rgba(14,18,28,.70) 100%);
  box-shadow:0 18px 48px rgba(0,0,0,.55),0 2px 0 rgba(255,255,255,.06) inset,0 0 0 1px rgba(255,255,255,.10) inset;
  border-radius:__R__px;overflow:hidden}
.sheen{position:absolute;top:0;bottom:0;width:38%;background:linear-gradient(100deg,transparent,rgba(255,255,255,.16),transparent)}
.kick{font-family:'VGPopS',sans-serif;letter-spacing:.22em;text-transform:uppercase;color:#FFC24B}
.big{font-family:'VGPopB',sans-serif;color:#fff;text-transform:uppercase;white-space:nowrap}
.anton{font-family:'VGAnton',sans-serif}
</style></head><body><div id="stage"></div>
<script>
(function(){
const S = __SPEC__;
const ZW = __ZW__, ZH = __ZH__, UNIT = __UNIT__;
const st = document.getElementById('stage');
const c01 = x => Math.max(0, Math.min(1, x));
const eOutExpo = x => x >= 1 ? 1 : 1 - Math.pow(2, -10 * x);
const eOutCubic = x => 1 - Math.pow(1 - x, 3);
const eInCubic = x => x * x * x;
const eOutBack = x => { const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); };
const spring = x => x >= 1 ? 1 : 1 - Math.exp(-6.5 * x) * Math.cos(9.5 * x);
const seg = (t, a, b) => c01((t - a) / (b - a));
const el = (tag, cls, css, html) => { const e = document.createElement(tag); if (cls) e.className = cls;
  if (css) e.style.cssText = css; if (html !== undefined) e.innerHTML = html; return e; };
const esc = s => String(s || '').replace(/[&<>"]/g, m => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[m]));
const ACC = S.accent || '#FF3B30';
let R = null;                                   // per-type render fn
const D = S.dur, TIN = __TIN__, TOUT = __TOUT__;
function outP(t) { return eInCubic(seg(t, D - TOUT, D)); }

// ---------------------------------------------------------------- NAME TAG
function mkName() {
  const u = UNIT, left = S.align === 'right' ? null : ZW * 0.055;
  const box = el('div', 'abs', `left:${left}px;top:${ZH*0.16}px;transform-style:preserve-3d`);
  const bar = el('div', 'abs', `left:0;top:0;width:${u*0.09}px;height:100%;background:linear-gradient(${ACC},#b3121a);border-radius:${u*0.05}px;box-shadow:0 0 ${u*0.5}px ${ACC}aa`);
  const pnl = el('div', 'panel', `position:relative;margin-left:${u*0.22}px;padding:${u*0.32}px ${u*0.7}px ${u*0.36}px ${u*0.55}px`);
  const kick = el('div', 'kick', `font-size:${u*0.30}px;margin-bottom:${u*0.08}px`, esc(S.kicker || ''));
  const nm = el('div', 'big', `font-size:${u*0.92}px;line-height:1.02`);
  const name = String(S.text || '').toUpperCase();
  const spans = [...name].map(ch => { const s = el('span', '', 'display:inline-block;white-space:pre', esc(ch)); nm.appendChild(s); return s; });
  const sub = el('div', '', `font-family:'VGPopS',sans-serif;font-size:${u*0.36}px;color:#cfd6e2;margin-top:${u*0.10}px;letter-spacing:.06em;text-transform:uppercase`, esc(S.sub || ''));
  const sh = el('div', 'sheen', '');
  if (S.kicker) pnl.appendChild(kick);
  pnl.appendChild(nm); if (S.sub) pnl.appendChild(sub); pnl.appendChild(sh);
  box.appendChild(pnl); box.appendChild(bar); st.appendChild(box);
  R = t => {
    const a = spring(seg(t, 0, TIN)), o = outP(t);
    box.style.transform = `translateX(${(1 - a) * -u * 2.2 - o * u * 1.2}px) rotateY(${(1 - eOutCubic(seg(t, 0, TIN))) * -38}deg)`;
    box.style.opacity = c01(seg(t, 0, 0.18)) * (1 - o);
    box.style.filter = `blur(${o * 8}px)`;
    bar.style.transform = `scaleY(${eOutExpo(seg(t, 0.05, 0.45))})`; bar.style.transformOrigin = 'top';
    pnl.style.clipPath = `inset(0 ${(1 - eOutExpo(seg(t, 0.12, 0.75))) * 100}% 0 0 round ${u*0.16}px)`;
    spans.forEach((s, k) => { const p = eOutCubic(seg(t, 0.22 + k * 0.022, 0.58 + k * 0.022));
      s.style.transform = `translateY(${(1 - p) * u * 0.55}px)`; s.style.opacity = p; s.style.filter = `blur(${(1 - p) * 6}px)`; });
    sub.style.opacity = eOutCubic(seg(t, 0.45, 0.85)); kick.style.opacity = eOutCubic(seg(t, 0.3, 0.7));
    const hs = seg(t, 0.55, 1.35); sh.style.left = `${-40 + hs * 150}%`; sh.style.opacity = hs > 0 && hs < 1 ? 1 : 0;
    box.style.scale = 1 + 0.012 * Math.sin(Math.max(0, t - TIN) * 1.3);
  };
}

// ---------------------------------------------------------------- SUBJECT LABEL (brackets + marker)
function mkLabel() {
  const u = UNIT;
  const box = el('div', 'abs', `left:${ZW*0.06}px;top:${ZH*0.20}px;padding:${u*0.30}px ${u*0.55}px`);
  const mk = el('div', 'abs', `left:${u*0.22}px;right:${u*0.22}px;bottom:${u*0.26}px;height:${u*1.12}px;box-shadow:0 ${u*0.12}px ${u*0.4}px rgba(0,0,0,.45);background:linear-gradient(90deg,#FFC24B,#FFD978);border-radius:${u*0.06}px;transform-origin:left`);
  const tx = el('div', 'big', `position:relative;font-size:${u*0.95}px;color:#fff;padding:0 ${u*0.12}px`, esc(String(S.text||'').toUpperCase()));
  const kick = el('div', 'kick', `position:relative;font-size:${u*0.28}px;margin-bottom:${u*0.04}px;color:#fff;opacity:.85`, esc(S.kicker || ''));
  const L = u * 0.5, th = u * 0.08;
  const corners = [0,1,2,3].map(k => { const c = el('div', 'abs', `width:${L}px;height:${L}px;border-color:${ACC};border-style:solid;border-width:0;filter:drop-shadow(0 0 8px ${ACC}99)`);
    if (k===0) c.style.cssText += `left:0;top:0;border-left-width:${th}px;border-top-width:${th}px`;
    if (k===1) c.style.cssText += `right:0;top:0;border-right-width:${th}px;border-top-width:${th}px`;
    if (k===2) c.style.cssText += `left:0;bottom:0;border-left-width:${th}px;border-bottom-width:${th}px`;
    if (k===3) c.style.cssText += `right:0;bottom:0;border-right-width:${th}px;border-bottom-width:${th}px`;
    box.appendChild(c); return c; });
  box.appendChild(mk); if (S.kicker) box.appendChild(kick); box.appendChild(tx); st.appendChild(box);
  R = t => {
    const a = eOutBack(seg(t, 0, 0.55)), o = outP(t);
    box.style.opacity = c01(seg(t, 0, 0.15)) * (1 - o);
    box.style.transform = `translateY(${(1 - eOutCubic(seg(t, 0, 0.5))) * u * 0.6}px) scale(${0.86 + 0.14 * a}) rotateX(${(1 - a) * 35}deg)`;
    box.style.filter = `blur(${o * 7}px)`;
    corners.forEach((c, k) => { const p = eOutExpo(seg(t, 0.08 + k * 0.05, 0.5 + k * 0.05));
      const dx = (k % 2 ? 1 : -1) * (1 - p) * u * 0.9, dy = (k < 2 ? -1 : 1) * (1 - p) * u * 0.5;
      c.style.transform = `translate(${dx}px,${dy}px)`; c.style.opacity = p; });
    const mp = eOutExpo(seg(t, 0.35, 0.85));
    mk.style.transform = `scaleX(${mp}) skewX(-8deg)`; mk.style.opacity = 0.96;
    const cv = Math.round(255 - 238 * c01((mp - 0.35) / 0.4));
    tx.style.color = `rgb(${cv},${cv},${cv})`;
    tx.style.textShadow = mp < 0.6 ? '0 4px 18px rgba(0,0,0,.8)' : 'none';
    tx.style.letterSpacing = `${(1 - eOutExpo(seg(t, 0.1, 0.7))) * 0.25 + 0.01}em`;
    box.style.scale = 1 + 0.01 * Math.sin(Math.max(0, t - TIN) * 1.4);
  };
}

// ---------------------------------------------------------------- BIG 3D YEAR
function mkYear() {
  const u = UNIT, txt = String(S.text || '');
  const fs = Math.min(ZH * 0.62, ZW * (txt.length <= 4 ? 0.30 : 0.20));
  const wrap = el('div', 'abs', `left:0;right:0;top:${ZH*0.05}px;text-align:center;transform-style:preserve-3d`);
  const row = el('div', 'anton', `display:inline-block;font-size:${fs}px;line-height:1;transform-style:preserve-3d`);
  let ext = ''; for (let k = 1; k <= 14; k++) ext += `${k*0.55}px ${k*0.8}px 0 hsl(220,12%,${30 - k*1.4}%),`;
  ext += `0 ${fs*0.12}px ${fs*0.18}px rgba(0,0,0,.55)`;
  const digs = [...txt].map(ch => { const d = el('span', '', `display:inline-block;color:#f4f6fa;background:linear-gradient(180deg,#ffffff 0%,#e9edf3 45%,#aab3c0 100%);-webkit-background-clip:text;background-clip:text;text-shadow:${ext};padding:0 ${fs*0.01}px`, esc(ch));
    const h = el('span', '', 'display:inline-block;transform-style:preserve-3d'); h.appendChild(d); row.appendChild(h); return h; });
  const line = el('div', 'abs', `left:${ZW*0.18}px;right:${ZW*0.18}px;top:${ZH*0.05 + fs*1.05}px;height:${u*0.06}px;background:linear-gradient(90deg,transparent,rgba(255,255,255,.85),transparent)`);
  const dot = el('div', 'abs', `top:${ZH*0.05 + fs*1.05 - u*0.13}px;width:${u*0.32}px;height:${u*0.32}px;border-radius:50%;background:${ACC};box-shadow:0 0 ${u*0.6}px ${ACC},0 0 0 ${u*0.08}px rgba(255,255,255,.9)`);
  const ticks = [0,1,2,3,4,5,6].map(k => { const tk = el('div', 'abs', `top:${ZH*0.05 + fs*1.05 - u*0.12}px;width:${u*0.05}px;height:${u*0.30}px;background:rgba(255,255,255,.7);left:${ZW*(0.22 + k*0.093)}px`); st.appendChild(tk); return tk; });
  const sub = el('div', 'kick', `position:absolute;left:0;right:0;text-align:center;top:${ZH*0.05 + fs*1.05 + u*0.35}px;font-size:${u*0.36}px;color:#fff;text-shadow:0 2px 12px #000`, esc(S.sub || ''));
  wrap.appendChild(row); st.appendChild(wrap); st.appendChild(line); st.appendChild(dot); st.appendChild(sub);
  R = t => {
    const o = outP(t);
    wrap.style.opacity = 1 - o; wrap.style.filter = `blur(${o * 10}px)`;
    wrap.style.transform = `translateZ(${(1 - eOutExpo(seg(t, 0, 0.9))) * -500 - o * 300}px) rotateX(${(1 - eOutCubic(seg(t, 0, 0.8))) * 22}deg)`;
    digs.forEach((d, k) => { const p = seg(t, 0.06 + k * 0.08, 0.62 + k * 0.08), e = spring(p);
      d.style.transform = `rotateX(${(1 - e) * -95}deg) translateY(${(1 - eOutCubic(p)) * -fs * 0.15}px)`;
      d.style.opacity = c01(p * 3); d.style.filter = `blur(${(1 - eOutCubic(p)) * 7}px)`; });
    const lp = eOutExpo(seg(t, 0.35, 1.0));
    line.style.transform = `scaleX(${lp})`; line.style.opacity = 1 - o;
    ticks.forEach((tk, k) => { tk.style.opacity = eOutCubic(seg(t, 0.45 + k * 0.04, 0.75 + k * 0.04)) * (1 - o) * 0.85; });
    dot.style.left = `${ZW * 0.20 + (ZW * 0.58) * eOutCubic(seg(t, 0.4, 1.15)) - u * 0.16}px`;
    dot.style.opacity = c01(seg(t, 0.4, 0.55)) * (1 - o);
    sub.style.opacity = eOutCubic(seg(t, 0.7, 1.05)) * (1 - o);
    sub.style.letterSpacing = `${0.22 + (1 - eOutExpo(seg(t, 0.7, 1.2))) * 0.4}em`;
    row.style.transform = `rotateY(${Math.sin(Math.max(0, t - TIN) * 0.9) * 4}deg)`;
  };
}

// ---------------------------------------------------------------- COUNTER
function mkCounter() {
  const u = UNIT;
  const target = Number(S.value || 0), dec = Number(S.decimals || 0), pre = S.prefix || '', suf = S.suffix || '';
  const fs = Math.min(ZH * 0.42, ZW * 0.17);
  const wrap = el('div', 'abs', `left:0;right:0;top:${ZH*0.08}px;text-align:center;transform-style:preserve-3d`);
  const num = el('div', 'anton', `display:inline-block;font-size:${fs}px;line-height:1;color:#fff;text-shadow:0 0 ${u*0.6}px rgba(255,194,75,.55),0 ${fs*0.06}px ${fs*0.14}px rgba(0,0,0,.7)`);
  const pS = el('span', '', `color:#FFC24B;font-size:.62em;vertical-align:.32em;margin-right:.06em`, esc(pre));
  const vS = el('span', '', '');
  const sS = el('span', '', `color:#FFC24B;font-size:.42em;margin-left:.12em;letter-spacing:.04em`, esc(suf));
  if (pre) num.appendChild(pS); num.appendChild(vS); if (suf) num.appendChild(sS);
  const bar = el('div', 'abs', `left:${ZW*0.25}px;right:${ZW*0.25}px;top:${ZH*0.08 + fs*1.06}px;height:${u*0.09}px;border-radius:${u}px;background:linear-gradient(90deg,${ACC},#FFC24B);box-shadow:0 0 ${u*0.5}px ${ACC}aa;transform-origin:center`);
  const lab = el('div', 'big', `position:absolute;left:0;right:0;text-align:center;top:${ZH*0.08 + fs*1.06 + u*0.32}px;font-size:${u*0.48}px;color:#fff;text-shadow:0 3px 14px #000;letter-spacing:.08em`, esc(String(S.label || '').toUpperCase()));
  wrap.appendChild(num); st.appendChild(wrap); st.appendChild(bar); st.appendChild(lab);
  const fmt = v => { let s = v.toFixed(dec); const [a, b] = s.split('.');
    const ind = S.indian ? a.replace(/(\d)(?=(\d\d)+\d$)/g, '$1,') : a.replace(/\B(?=(\d{3})+(?!\d))/g, ','); return b ? ind + '.' + b : ind; };
  R = t => {
    const o = outP(t), p = eOutExpo(seg(t, 0.05, Math.min(D * 0.55, 1.6)));
    vS.textContent = fmt(target * p);
    wrap.style.opacity = c01(seg(t, 0, 0.15)) * (1 - o);
    wrap.style.transform = `scale(${0.7 + 0.3 * eOutBack(seg(t, 0, 0.6))}) rotateX(${(1 - eOutCubic(seg(t, 0, 0.6))) * 30}deg)`;
    wrap.style.filter = `blur(${o * 9 + (1 - eOutCubic(seg(t, 0, 0.35))) * 6}px)`;
    bar.style.transform = `scaleX(${eOutExpo(seg(t, 0.25, 0.9))})`; bar.style.opacity = 1 - o;
    lab.style.opacity = eOutCubic(seg(t, 0.5, 0.9)) * (1 - o);
    lab.style.transform = `translateY(${(1 - eOutCubic(seg(t, 0.5, 0.9))) * u * 0.4}px)`;
    num.style.transform = `translateZ(${Math.sin(Math.max(0, t - TIN) * 1.2) * 12}px)`;
  };
}

// ---------------------------------------------------------------- PLACE PIN
function mkPlace() {
  const u = UNIT, x0 = ZW * 0.07, y0 = ZH * 0.12;
  const pinW = u * 1.25, pinH = pinW * 1.35;
  const pin = el('div', 'abs', `left:${x0}px;top:${y0}px;width:${pinW}px;height:${pinH}px;filter:drop-shadow(0 ${u*0.18}px ${u*0.25}px rgba(0,0,0,.6))`,
    `<svg viewBox="0 0 40 54" width="${pinW}" height="${pinH}"><defs><linearGradient id="pg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ff5a4e"/><stop offset="1" stop-color="#c1121f"/></linearGradient></defs><path d="M20 53C20 53 3 31 3 19A17 17 0 0 1 37 19C37 31 20 53 20 53Z" fill="url(#pg)" stroke="#fff" stroke-width="2.2"/><circle cx="20" cy="19" r="6.5" fill="#fff"/></svg>`);
  const rings = [0,1,2].map(k => { const r = el('div', 'abs', `left:${x0 + pinW/2 - u*0.5}px;top:${y0 + pinH - u*0.25}px;width:${u}px;height:${u*0.5}px;border-radius:50%;border:${u*0.06}px solid ${ACC}`); st.appendChild(r); return r; });
  const pnl = el('div', 'panel abs', `left:${x0 + pinW + u*0.35}px;top:${y0 + pinH*0.12}px;padding:${u*0.24}px ${u*0.6}px ${u*0.28}px ${u*0.5}px`);
  const kick = el('div', 'kick', `font-size:${u*0.28}px`, esc(S.kicker || 'LOCATION'));
  const nm = el('div', 'big', `font-size:${u*0.82}px;line-height:1.05`, esc(String(S.text || '').toUpperCase()));
  const sub = el('div', '', `font-family:'VGPopS',sans-serif;font-size:${u*0.34}px;color:#cfd6e2;letter-spacing:.08em;text-transform:uppercase`, esc(S.sub || ''));
  const sh = el('div', 'sheen', '');
  pnl.appendChild(kick); pnl.appendChild(nm); if (S.sub) pnl.appendChild(sub); pnl.appendChild(sh);
  st.appendChild(pnl); st.appendChild(pin);
  R = t => {
    const o = outP(t), d = seg(t, 0, 0.55);
    pin.style.transform = `translateY(${(1 - spring(d)) * -u * 3.2}px) scale(${1 + (1 - c01(d * 2.2)) * 0.15}, ${1 - (1 - c01(d * 2.2)) * 0.1})`;
    pin.style.opacity = c01(d * 4) * (1 - o);
    rings.forEach((r, k) => { const ph = ((Math.max(0, t - 0.45) + k * 0.55) % 1.65) / 1.65;
      r.style.transform = `scale(${0.4 + ph * 2.6})`; r.style.opacity = (t > 0.45 ? (1 - ph) * 0.9 : 0) * (1 - o); });
    const pp = eOutExpo(seg(t, 0.28, 0.9));
    pnl.style.clipPath = `inset(0 ${(1 - pp) * 100}% 0 0 round ${u*0.16}px)`;
    pnl.style.transform = `translateX(${(1 - pp) * -u * 0.8}px) rotateY(${(1 - pp) * -25}deg)`;
    pnl.style.opacity = (1 - o); pnl.style.filter = `blur(${o * 8}px)`;
    const hs = seg(t, 0.75, 1.5); sh.style.left = `${-40 + hs * 150}%`; sh.style.opacity = hs > 0 && hs < 1 ? 1 : 0;
  };
}

// ---------------------------------------------------------------- DATE CHIP
function mkDate() {
  const u = UNIT, w = u * 3.0;
  const card = el('div', 'abs', `right:${ZW*0.08}px;top:${ZH*0.10}px;width:${w}px;border-radius:${u*0.22}px;overflow:hidden;background:#f7f5f0;box-shadow:0 ${u*0.3}px ${u*0.7}px rgba(0,0,0,.55);transform-origin:top center;text-align:center`);
  const hd = el('div', '', `background:linear-gradient(${ACC},#b3121a);color:#fff;font-family:'VGPopB',sans-serif;font-size:${u*0.46}px;letter-spacing:.14em;padding:${u*0.10}px 0`, esc(String(S.month || '').toUpperCase()));
  const dd = el('div', 'anton', `font-size:${u*1.55}px;color:#111;line-height:1.05;padding-top:${u*0.06}px`, esc(S.day || ''));
  const yy = el('div', '', `font-family:'VGPopS',sans-serif;font-size:${u*0.40}px;color:#444;padding-bottom:${u*0.14}px;letter-spacing:.1em`, esc(S.year || ''));
  card.appendChild(hd); if (S.day) card.appendChild(dd); if (S.year) card.appendChild(yy); st.appendChild(card);
  R = t => {
    const o = outP(t), p = seg(t, 0, 0.7);
    card.style.transform = `perspective(900px) rotateX(${(1 - spring(p)) * -85}deg) translateY(${(1 - eOutCubic(p)) * -u * 0.8}px) rotateZ(${-3 + Math.sin(Math.max(0, t - TIN) * 1.1) * 1.2}deg)`;
    card.style.opacity = c01(p * 4) * (1 - o); card.style.filter = `blur(${o * 8}px)`;
  };
}

// ---------------------------------------------------------------- STAMP
function mkStamp() {
  const u = UNIT, txt = String(S.text || '').toUpperCase();
  const fs = Math.min(u * 1.7, ZW * 0.75 / Math.max(4, txt.length) * 1.55);
  const s = el('div', 'abs', `left:50%;top:${ZH*0.40}px;font-family:'VGAnton',sans-serif;font-size:${fs}px;letter-spacing:.06em;color:${ACC};padding:${fs*0.10}px ${fs*0.32}px;border:${fs*0.09}px solid ${ACC};border-radius:${fs*0.14}px;box-shadow:0 0 0 ${fs*0.05}px rgba(0,0,0,0),inset 0 0 0 ${fs*0.05}px ${ACC};filter:url(#grunge) drop-shadow(0 ${u*0.12}px ${u*0.3}px rgba(0,0,0,.45));white-space:nowrap;background:rgba(255,59,48,.10);text-shadow:0 0 1px ${ACC}`, esc(txt));
  st.insertAdjacentHTML('beforeend', `<svg width="0" height="0" style="position:absolute"><filter id="grunge"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="7" result="n"/><feColorMatrix in="n" type="matrix" values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 -0.75 1.18" result="m"/><feComposite in="SourceGraphic" in2="m" operator="in"/></filter></svg>`);
  st.appendChild(s);
  R = t => {
    const o = outP(t), p = seg(t, 0, 0.32);
    const sc = p < 1 ? 2.6 - 1.6 * eInCubic(p) : 1 + 0.06 * Math.exp(-(t - 0.32) * 9) * Math.cos((t - 0.32) * 40);
    s.style.transform = `translate(-50%,-50%) scale(${sc}) rotate(${-11 + (1 - c01(p)) * 9}deg)`;
    s.style.opacity = c01(p * 2.5) * (1 - o);
  };
}

const MK = {name: mkName, label: mkLabel, year: mkYear, counter: mkCounter, place: mkPlace, date: mkDate, stamp: mkStamp};
(MK[S.type] || mkLabel)();
window.renderAt = t => { R(Math.max(0, Math.min(D, t))); return true; };
window.renderAt(0);
})();
</script></body></html>"""


def _find_chrome():
    for n in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        p = shutil.which(n)
        if p:
            return p
    return None


class OverlayRenderer:
    """Ek Chrome – poori video ke saare overlays (har overlay pe naya Chrome nahi = tez)."""

    def __init__(self, W, H, fps=30):
        self.W, self.H, self.fps = int(W), int(H), int(fps)
        self.unit = round(min(W, H) * (0.086 if W < H else 0.060), 2)
        self.fonts = _font_css()
        self.proc = None
        self.cdp = None
        self.tmp = Path(tempfile.mkdtemp(prefix="vg_ovr_"))

    # -------------------------------------------------- chrome
    def _start(self):
        if self.cdp:
            return True
        chrome = _find_chrome()
        if not chrome:
            log("   (overlay: Chrome nahi mila – parat skip)", show=False)
            return False
        from cine.ai_explainer import _CDPClient
        s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
        self.proc = subprocess.Popen([chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage",
                                      "--hide-scrollbars", "--force-color-profile=srgb", f"--window-size={self.W},{self.H}",
                                      f"--remote-debugging-port={port}", "--remote-allow-origins=*",
                                      f"--user-data-dir={self.tmp / 'prof'}", "about:blank"],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
        ws = None
        for _ in range(60):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=1.5) as r:
                    for tab in json.loads(r.read().decode()):
                        if tab.get("type") == "page" and tab.get("webSocketDebuggerUrl"):
                            ws = tab["webSocketDebuggerUrl"]; break
                if ws:
                    break
            except Exception:
                time.sleep(0.15)
        if not ws:
            self.close(); return False
        self.cdp = _CDPClient(ws, timeout=30.0)
        self.cdp.call("Page.enable")
        self.cdp.call("Emulation.setDeviceMetricsOverride", {"width": self.W, "height": self.H, "deviceScaleFactor": 1,
                                                             "mobile": False})
        self.cdp.call("Emulation.setDefaultBackgroundColorOverride", {"color": {"r": 0, "g": 0, "b": 0, "a": 0}})
        return True

    def close(self):
        try:
            if self.cdp:
                self.cdp.close()
        except Exception:
            pass
        try:
            if self.proc:
                self.proc.terminate(); self.proc.wait(timeout=3)
        except Exception:
            try:
                self.proc.kill()
            except Exception:
                pass
        self.cdp = None; self.proc = None
        shutil.rmtree(self.tmp, ignore_errors=True)

    # -------------------------------------------------- one overlay
    def render(self, spec, dur, out_dir):
        """spec -> {"frames": [(png, sec)], "x", "y", "w", "h", "dur"} ya None."""
        try:
            if not self._start():
                return None
            dur = max(1.4, float(dur))
            zone = spec.get("zone") or ZONE_OF.get(spec.get("type"), "low")
            zx, zy, zw, zh = zones(self.W, self.H)[zone]
            sp = dict(spec, dur=dur)
            html = (_PAGE.replace("__FONTS__", self.fonts).replace("__W__", str(self.W)).replace("__H__", str(self.H))
                    .replace("__ZW__", str(zw)).replace("__ZH__", str(zh)).replace("__UNIT__", str(self.unit))
                    .replace("__R__", str(int(self.unit * 0.16))).replace("__TIN__", str(T_IN)).replace("__TOUT__", str(T_OUT))
                    .replace("__SPEC__", json.dumps(sp, ensure_ascii=False)))
            fid = self.cdp.call("Page.getFrameTree")["frameTree"]["frame"]["id"]
            self.cdp.call("Page.setDocumentContent", {"frameId": fid, "html": html})
            for _ in range(40):
                r = self.cdp.call("Runtime.evaluate", {"expression": "(typeof window.renderAt==='function') && "
                                                                     "(!document.fonts || document.fonts.status==='loaded')",
                                                       "returnByValue": True})
                if (r.get("result") or {}).get("value") is True:
                    break
                time.sleep(0.05)
            out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
            fps = self.fps
            times = []                                     # (t, hold_seconds)
            n_in = int(round(T_IN * fps))
            for k in range(n_in):
                times.append((k / fps, 1.0 / fps))
            hold = max(0.0, dur - T_IN - T_OUT)
            n_h = max(1, int(round(hold * HOLD_FPS)))
            for k in range(n_h):
                times.append((T_IN + k * hold / n_h, hold / n_h))
            n_out = int(round(T_OUT * fps))
            for k in range(n_out + 1):
                times.append((dur - T_OUT + k / fps, 1.0 / fps))
            frames = []
            clip = {"x": 0, "y": 0, "width": zw, "height": zh, "scale": 1}
            for k, (t, d) in enumerate(times):
                self.cdp.call("Runtime.evaluate", {"expression": f"window.renderAt({t:.4f})"})
                shot = self.cdp.call("Page.captureScreenshot", {"format": "png", "clip": clip, "captureBeyondViewport": False})
                p = out_dir / f"f{k:04d}.png"
                p.write_bytes(base64.b64decode(shot["data"]))
                frames.append((p, d))
            return {"frames": frames, "x": zx, "y": zy, "w": zw, "h": zh, "dur": dur, "type": spec.get("type")}
        except Exception as e:
            log(f"   (overlay render skip: {str(e)[:100]})", show=False)
            try:
                self.close()
            except Exception:
                pass
            return None


def _blank_png(path, w, h):
    from PIL import Image
    Image.new("RGBA", (int(w), int(h)), (0, 0, 0, 0)).save(path)
    return path


def composite(shot_mp4, clips, W, H, enc, fps=30):
    """shot_mp4 ke upar overlays lagao. clips = [(clip_dict, t_start)]. Return shot_mp4 (in-place) ya None."""
    shot_mp4 = Path(shot_mp4)
    clips = [(c, max(0.0, float(t))) for c, t in clips if c and c.get("frames")]
    if not clips or not shot_mp4.exists():
        return None
    try:
        inputs = ["-i", str(shot_mp4)]
        fc = []; last = "[0:v]"
        for n, (c, t0) in enumerate(clips):
            d = Path(c["frames"][0][0]).parent
            lst = d / f"list_{n}.txt"
            lines = []
            if t0 > 0.001:
                bp = _blank_png(d / "blank.png", c["w"], c["h"])
                lines += [f"file '{bp.as_posix()}'", f"duration {t0:.4f}"]
            for p, sec in c["frames"]:
                lines += [f"file '{Path(p).as_posix()}'", f"duration {sec:.4f}"]
            lines.append(f"file '{Path(c['frames'][-1][0]).as_posix()}'")
            lst.write_text("\n".join(lines) + "\n", encoding="utf-8")
            inputs += ["-f", "concat", "-safe", "0", "-i", str(lst)]
            fc.append(f"[{n + 1}:v]fps={fps},format=rgba[o{n}]")
            fc.append(f"{last}[o{n}]overlay={c['x']}:{c['y']}:eof_action=pass:format=auto[v{n}]")
            last = f"[v{n}]"
        tmp = shot_mp4.with_suffix(".ovl.mp4")
        cmd = (["ffmpeg", "-y", "-v", "error", "-nostdin"] + inputs +
               ["-filter_complex", ";".join(fc), "-map", last, "-an", "-r", str(fps)] + list(enc) + [str(tmp)])
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0 or not tmp.exists() or tmp.stat().st_size < 5000:
            log(f"   (overlay composite fail: {r.stderr[-200:]})", show=False)
            tmp.unlink(missing_ok=True)
            return None
        tmp.replace(shot_mp4)
        return shot_mp4
    except Exception as e:
        log(f"   (overlay composite skip: {str(e)[:100]})", show=False)
        return None
