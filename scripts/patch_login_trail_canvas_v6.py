#!/usr/bin/env python3
"""LOGIN_TRAIL_CANVAS_V6 — tapered energy trail via canvas + particles; hide ships."""
from pathlib import Path
import re

p = Path("src/components/LoginScene.tsx")
if not p.exists() or p.stat().st_size < 3000:
    print("skip")
    raise SystemExit(0)

s = p.read_text()
if "LOGIN_TRAIL_CANVAS_V6" in s and "trailCanvasRef" in s and "pathGlowRef = useRef" in s:
    print("already V6")
    raise SystemExit(0)

if "LOGIN_TRAIL_CANVAS_V6" not in s:
    s = "/* LOGIN_TRAIL_CANVAS_V6 */\n" + s

if "SpaceFlybys" in s:
    s = re.sub(r"import\s*\{?\s*SpaceFlybys\s*\}?\s*from\s*['\"]\./LoginFlybys['\"];?\n?", "", s)
    s = s.replace("<SpaceFlybys />", "")
    print("no ships")
if "SpacePlanets" in s:
    s = re.sub(r"import\s+SpacePlanets\s+from\s*['\"]\./SpacePlanets['\"];?\n?", "", s)
    s = s.replace("<SpacePlanets />", "")

s = re.sub(
    r"const TRAIL_MAX_DIST = \d+;.*",
    "const TRAIL_MAX_DIST = 200; // LOGIN_TRAIL_CANVAS_V6",
    s,
    count=1,
)
if "TRAIL_DRIFT" not in s:
    s = s.replace(
        "const TRAIL_MAX_DIST = 200; // LOGIN_TRAIL_CANVAS_V6",
        "const TRAIL_MAX_DIST = 200; // LOGIN_TRAIL_CANVAS_V6\nconst TRAIL_DRIFT = 0.12;",
        1,
    )

if "pathGlowRef = useRef" not in s:
    s = s.replace(
        "const pilotRef = useRef<HTMLDivElement>(null);",
        "const pilotRef = useRef<HTMLDivElement>(null);\n"
        "  const pathGlowRef = useRef<SVGPathElement>(null);\n"
        "  const pathSoftRef = useRef<SVGPathElement>(null);\n"
        "  const pathMainRef = useRef<SVGPathElement>(null);\n"
        "  const pathCoreRef = useRef<SVGPathElement>(null);\n"
        "  const trailCanvasRef = useRef<HTMLCanvasElement>(null);",
        1,
    )
    print("refs+canvas")
elif "trailCanvasRef" not in s:
    s = s.replace(
        "const pathCoreRef = useRef<SVGPathElement>(null);",
        "const pathCoreRef = useRef<SVGPathElement>(null);\n"
        "  const trailCanvasRef = useRef<HTMLCanvasElement>(null);",
        1,
    )
    print("canvas ref")

if "trailLenScale" not in s:
    s = s.replace(
        "let trail: TrailPoint[] = [];",
        "let trail: TrailPoint[] = [];\n    let trailLenScale = 1;",
        1,
    )

CANVAS_DRAW = r"""
        // Continuous wake when paused
        if (mode !== 'portal' && trail.length > 1) {
          const drift = (typeof TRAIL_DRIFT !== 'undefined' ? TRAIL_DRIFT : 0.12) * dt;
          const bx = -Math.cos(heading) * drift;
          const by = -Math.sin(heading) * drift;
          for (let i = 0; i < trail.length; i++) {
            const pt = trail[i] as TrailPoint & { t?: number };
            trail[i] = { ...pt, x: pt.x + bx, y: pt.y + by };
          }
        }
        const maxDist = TRAIL_MAX_DIST * Math.max(0.08, Math.min(1, trailLenScale));
        trail = trimTrail([{ x, y, t: now }, ...trail], maxDist);
        if (trail.length % 2 === 0) setSparks(trail.slice(0, 16));

        // Canvas tapered energy trail (thick at pilot -> thin tip)
        const cnv = trailCanvasRef.current;
        const stageEl = stageRef.current;
        if (cnv && stageEl && trail.length >= 2) {
          const wr = stageEl.getBoundingClientRect();
          const dpr = Math.min(window.devicePixelRatio || 1, 2);
          const cw = Math.max(1, Math.floor(wr.width));
          const ch = Math.max(1, Math.floor(wr.height));
          if (cnv.width !== Math.floor(cw * dpr) || cnv.height !== Math.floor(ch * dpr)) {
            cnv.width = Math.floor(cw * dpr);
            cnv.height = Math.floor(ch * dpr);
            cnv.style.width = cw + 'px';
            cnv.style.height = ch + 'px';
          }
          const ctx = cnv.getContext('2d');
          if (ctx) {
            ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
            ctx.clearRect(0, 0, cw, ch);
            const pts = trail;
            const n = pts.length;
            const baseOp = 0.45 + 0.55 * trailLenScale;
            for (let i = 0; i < n - 1; i++) {
              const t = i / Math.max(1, n - 1);
              const a = pts[i];
              const b = pts[i + 1];
              const w = (18 * (1 - t) * (1 - t) + 1.5) * Math.max(0.15, trailLenScale);
              const alpha = baseOp * (1 - t * 0.88);
              ctx.beginPath();
              ctx.strokeStyle = `rgba(124, 58, 237, ${0.3 * alpha})`;
              ctx.lineWidth = w * 2.6;
              ctx.lineCap = 'round';
              ctx.moveTo(a.x, a.y);
              ctx.lineTo(b.x, b.y);
              ctx.stroke();
              ctx.beginPath();
              ctx.strokeStyle = `rgba(167, 139, 250, ${0.6 * alpha})`;
              ctx.lineWidth = w * 1.35;
              ctx.lineCap = 'round';
              ctx.moveTo(a.x, a.y);
              ctx.lineTo(b.x, b.y);
              ctx.stroke();
              ctx.beginPath();
              ctx.strokeStyle = `rgba(245, 208, 254, ${0.95 * alpha})`;
              ctx.lineWidth = Math.max(1.1, w * 0.42);
              ctx.lineCap = 'round';
              ctx.moveTo(a.x, a.y);
              ctx.lineTo(b.x, b.y);
              ctx.stroke();
              if (i % 3 === 0 && t < 0.85) {
                const px = a.x + (Math.random() - 0.5) * w * 0.6;
                const py = a.y + (Math.random() - 0.5) * w * 0.6;
                ctx.beginPath();
                ctx.fillStyle = `rgba(233, 213, 255, ${0.55 * alpha})`;
                ctx.arc(px, py, 1.2 + (1 - t) * 1.8, 0, Math.PI * 2);
                ctx.fill();
              }
            }
          }
        }
        for (const ref of [pathGlowRef, pathSoftRef, pathMainRef, pathCoreRef]) {
          if (ref?.current) ref.current.setAttribute('d', '');
        }
"""

if "trailCanvasRef.current" not in s or "18 * (1 - t)" not in s:
    old_plain = (
        "        trail = trimTrail([{ x, y, t: now }, ...trail], TRAIL_MAX_DIST);\n"
        "        if (trail.length % 3 === 0) setSparks(trail.slice(0, 12));"
    )
    if old_plain in s:
        s = s.replace(old_plain, CANVAS_DRAW.strip(), 1)
        print("canvas draw plain")
    else:
        m = re.search(
            r"const maxDist = TRAIL_MAX_DIST[\s\S]{20,1500}?pathCoreRef\.current\.style\.opacity = String\(op\);\s*\}",
            s,
        )
        if m:
            s = s[: m.start()] + CANVAS_DRAW.strip() + s[m.end() :]
            print("canvas draw replace v5")
        elif "if (now - lastSample >= SAMPLE_MS) {" in s:
            s = s.replace(
                "if (now - lastSample >= SAMPLE_MS) {",
                "if (now - lastSample >= SAMPLE_MS) {\n" + CANVAS_DRAW,
                1,
            )
            print("canvas draw insert")
        else:
            print("WARN no sample block")

if "ref={trailCanvasRef}" not in s:
    canvas_tag = (
        "\n      <canvas\n"
        "        ref={trailCanvasRef}\n"
        '        className="absolute inset-0 w-full h-full pointer-events-none"\n'
        "        aria-hidden\n"
        "      />"
    )
    idx = s.find("login-pilot-stage")
    svg_close = s.find("</svg>", idx) if idx >= 0 else -1
    if svg_close > 0:
        s = s[: svg_close + 6] + canvas_tag + s[svg_close + 6 :]
        print("canvas element after svg")
    else:
        m = re.search(r'className="login-pilot-stage[^"]*"[^>]*>', s)
        if m:
            s = s[: m.end()] + canvas_tag + s[m.end() :]
            print("canvas element after stage")
        else:
            print("WARN no canvas insert point")

if "trailLenScale = 0.12" not in s:
    for old in [
        "opacityGoal = 0;\n      scaleGoal = 0.35;",
        "opacityGoal = 0;\n      scaleGoal = 0.3;",
    ]:
        if old in s:
            s = s.replace(old, old + "\n      trailLenScale = 0.12;", 1)
            print("warp shrink")
            break

if "trailLenScale = 1" not in s and "portalPhase = null;\n          mode = 'cruise';" in s:
    s = s.replace(
        "portalPhase = null;\n          mode = 'cruise';",
        "portalPhase = null;\n          trailLenScale = 1;\n          mode = 'cruise';",
        1,
    )
    print("warp grow")

css = Path("src/login-galaxy-polish.css")
if css.exists():
    c = css.read_text()
    if "LOGIN_TRAIL_CANVAS_V6" not in c:
        c += (
            "\n/* LOGIN_TRAIL_CANVAS_V6 */\n"
            ".login-flybys, .login-flyby, .login-flyby-craft, .login-shooting-layer {\n"
            "  display: none !important; opacity: 0 !important; pointer-events: none !important;\n"
            "}\n"
        )
        css.write_text(c)

p.write_text(s)
print("braces", s.count("{") - s.count("}"))
print("LOGIN_TRAIL_CANVAS_V6 done", "trailCanvasRef" in s, "18 * (1 - t)" in s)
