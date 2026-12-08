#!/usr/bin/env python3
"""LOGIN_HERO_TRAIL_V5
- Energy comet trail: thicker near pilot, thinner at tip, glow fades, particles
- Trail keeps streaming when pilot pauses; shrinks on warp, grows after
- Remove SpaceFlybys / spaceships from login cosmos
"""
from pathlib import Path
import re

p = Path("src/components/LoginScene.tsx")
if not p.exists() or p.stat().st_size < 3000:
    print("skip LoginScene")
    raise SystemExit(0)

s = p.read_text()
if "LOGIN_HERO_TRAIL_V5" not in s:
    s = "/* LOGIN_HERO_TRAIL_V5 */\n" + s

if "SpaceFlybys" in s:
    s = re.sub(r"import\s*\{\s*SpaceFlybys\s*\}\s*from\s*['\"]\./LoginFlybys['\"];?\n?", "", s)
    s = re.sub(r"import\s+SpaceFlybys\s+from\s+['\"]\./LoginFlybys['\"];?\n?", "", s)
    s = s.replace("<SpaceFlybys />", "")
    print("removed SpaceFlybys")

if "SpacePlanets" in s:
    s = re.sub(r"import\s+SpacePlanets\s+from\s+['\"]\./SpacePlanets['\"];?\n?", "", s)
    s = s.replace("<SpacePlanets />", "")
    print("removed SpacePlanets")

s = s.replace(
    'className="login-flybys',
    'className="login-flybys hidden pointer-events-none opacity-0',
)

s = re.sub(
    r"const TRAIL_MAX_DIST = \d+;",
    "const TRAIL_MAX_DIST = 180; // LOGIN_HERO_TRAIL_V5 medium length",
    s,
    count=1,
)
if "TRAIL_DRIFT" not in s:
    s = s.replace(
        "const TRAIL_MAX_DIST = 180; // LOGIN_HERO_TRAIL_V5 medium length",
        "const TRAIL_MAX_DIST = 180; // LOGIN_HERO_TRAIL_V5 medium length\nconst TRAIL_DRIFT = 0.11; // keeps wake moving when pilot pauses",
        1,
    )

m = re.search(
    r'<svg className="absolute inset-0 w-full h-full overflow-visible"[^>]*>[\s\S]*?</svg>',
    s,
)
if m and ("loginWake" in m.group(0) or "login-light-trail" in m.group(0)):
    new_svg = """<svg className="absolute inset-0 w-full h-full overflow-visible" aria-hidden>
        <defs>
          <linearGradient id="loginWake" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="#e9d5ff" stopOpacity="0.95" />
            <stop offset="35%" stopColor="#c4b5fd" stopOpacity="0.75" />
            <stop offset="70%" stopColor="#a78bfa" stopOpacity="0.35" />
            <stop offset="100%" stopColor="#7c3aed" stopOpacity="0" />
          </linearGradient>
          <linearGradient id="loginWakeCore" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="#ffffff" stopOpacity="0.95" />
            <stop offset="40%" stopColor="#f5d0fe" stopOpacity="0.7" />
            <stop offset="100%" stopColor="#c4b5fd" stopOpacity="0" />
          </linearGradient>
          <filter id="loginWakeBlur" x="-40%" y="-40%" width="180%" height="180%">
            <feGaussianBlur stdDeviation="3.2" />
          </filter>
          <filter id="loginWakeSoft" x="-50%" y="-50%" width="200%" height="200%">
            <feGaussianBlur stdDeviation="6" />
          </filter>
        </defs>
        <path ref={pathGlowRef} d="" fill="none" stroke="url(#loginWake)" strokeWidth="14" strokeLinecap="round" strokeLinejoin="round" opacity="0.35" filter="url(#loginWakeSoft)" className="login-light-trail" />
        <path ref={pathSoftRef} d="" fill="none" stroke="url(#loginWake)" strokeWidth="7" strokeLinecap="round" strokeLinejoin="round" opacity="0.55" filter="url(#loginWakeBlur)" className="login-light-trail" />
        <path ref={pathMainRef} d="" fill="none" stroke="url(#loginWake)" strokeWidth="3.6" strokeLinecap="round" strokeLinejoin="round" opacity="0.9" className="login-light-trail" />
        <path ref={pathCoreRef} d="" fill="none" stroke="url(#loginWakeCore)" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" opacity="0.95" className="login-light-trail" />
      </svg>"""
    s = s[: m.start()] + new_svg + s[m.end() :]
    print("energy SVG layers")

# ALWAYS declare refs (JSX may already mention pathGlowRef without useRef)
if "pathGlowRef = useRef" not in s:
    if "const pilotRef = useRef<HTMLDivElement>(null);" in s:
        s = s.replace(
            "const pilotRef = useRef<HTMLDivElement>(null);",
            """const pilotRef = useRef<HTMLDivElement>(null);
  const pathGlowRef = useRef<SVGPathElement>(null);
  const pathSoftRef = useRef<SVGPathElement>(null);
  const pathMainRef = useRef<SVGPathElement>(null);
  const pathCoreRef = useRef<SVGPathElement>(null);""",
            1,
        )
        print("path refs after pilotRef")
    elif "const stageRef = useRef<HTMLDivElement>(null);" in s:
        s = s.replace(
            "const stageRef = useRef<HTMLDivElement>(null);",
            """const stageRef = useRef<HTMLDivElement>(null);
  const pathGlowRef = useRef<SVGPathElement>(null);
  const pathSoftRef = useRef<SVGPathElement>(null);
  const pathMainRef = useRef<SVGPathElement>(null);
  const pathCoreRef = useRef<SVGPathElement>(null);""",
            1,
        )
        print("path refs after stageRef")
    else:
        print("WARN no injection point for path refs")
elif "pathMainRef = useRef" not in s:
    s = s.replace(
        "const pathGlowRef = useRef<SVGPathElement>(null);",
        """const pathGlowRef = useRef<SVGPathElement>(null);
  const pathSoftRef = useRef<SVGPathElement>(null);
  const pathMainRef = useRef<SVGPathElement>(null);
  const pathCoreRef = useRef<SVGPathElement>(null);""",
        1,
    )
    print("path refs complete")

if "trailLenScale" not in s:
    s = s.replace(
        "let trail: TrailPoint[] = [];",
        "let trail: TrailPoint[] = [];\n    let trailLenScale = 1;",
        1,
    )
    print("trailLenScale")

if "TRAIL_DRIFT" in s and "Continuous wake" not in s:
    sample_anchor = "if (now - lastSample >= SAMPLE_MS) {"
    if sample_anchor in s:
        inject = """// Continuous wake: drift old points so trail keeps flowing when pilot pauses
      if (mode !== 'portal' && trail.length > 1) {
        const drift = (typeof TRAIL_DRIFT !== 'undefined' ? TRAIL_DRIFT : 0.11) * dt;
        const bx = -Math.cos(heading) * drift;
        const by = -Math.sin(heading) * drift;
        for (let i = 0; i < trail.length; i++) {
          const pt = trail[i] as TrailPoint & { t?: number };
          trail[i] = { ...pt, x: pt.x + bx, y: pt.y + by };
        }
      }

      """ + sample_anchor
        s = s.replace(sample_anchor, inject, 1)
        print("continuous drift")

if "pathGlowRef.current.setAttribute" not in s:
    old_sample = """        trail = trimTrail([{ x, y, t: now }, ...trail], TRAIL_MAX_DIST);
        if (trail.length % 3 === 0) setSparks(trail.slice(0, 12));
      }"""
    new_sample = """        const maxDist = TRAIL_MAX_DIST * Math.max(0.08, Math.min(1, trailLenScale));
        trail = trimTrail([{ x, y, t: now }, ...trail], maxDist);
        if (trail.length % 2 === 0) setSparks(trail.slice(0, 14));

        const d = trailPath(trail, 0, 0, 0);
        const op = 0.35 + 0.65 * Math.max(0.08, trailLenScale);
        if (pathGlowRef.current) {
          pathGlowRef.current.setAttribute('d', d);
          pathGlowRef.current.style.opacity = String(0.32 * op);
        }
        if (pathSoftRef.current) {
          pathSoftRef.current.setAttribute('d', d);
          pathSoftRef.current.style.opacity = String(0.55 * op);
        }
        if (pathMainRef.current) {
          pathMainRef.current.setAttribute('d', d);
          pathMainRef.current.style.opacity = String(0.92 * op);
        }
        if (pathCoreRef.current) {
          pathCoreRef.current.setAttribute('d', d);
          pathCoreRef.current.style.opacity = String(op);
        }
      }"""
    if old_sample in s:
        s = s.replace(old_sample, new_sample, 1)
        print("tapered path update")
    else:
        alt = """        trail = trimTrail([{ x, y, t: now }, ...trail], TRAIL_MAX_DIST);
        if (trail.length % 3 === 0) setSparks(trail.slice(0, 12));"""
        if alt in s:
            s = s.replace(alt, new_sample.replace("      }", "").rstrip(), 1)
            print("tapered path update soft")
        else:
            print("sample block miss")

if "trailLenScale = 0.12" not in s:
    for old, new in [
        (
            "opacityGoal = 0;\n      scaleGoal = 0.35;",
            "opacityGoal = 0;\n      scaleGoal = 0.35;\n      trailLenScale = 0.12;",
        ),
        (
            "opacityGoal = 0;\n      scaleGoal = 0.3;",
            "opacityGoal = 0;\n      scaleGoal = 0.3;\n      trailLenScale = 0.12;",
        ),
    ]:
        if old in s and "trailLenScale = 0.12" not in s:
            s = s.replace(old, new, 1)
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
    if "LOGIN_HERO_TRAIL_V5" not in c:
        c += """
/* LOGIN_HERO_TRAIL_V5 — hide spaceships / flybys on login */
.login-flybys,
.login-flyby,
.login-flyby-craft,
.login-shooting-layer { display: none !important; opacity: 0 !important; pointer-events: none !important; }
.login-light-trail { transition: opacity 0.2s ease; }
"""
        css.write_text(c)
        print("css hide ships")

# SAFETY: path refs must be declared with useRef
if "pathGlowRef = useRef" not in s and "const pilotRef = useRef<HTMLDivElement>(null);" in s:
    s = s.replace(
        "const pilotRef = useRef<HTMLDivElement>(null);",
        """const pilotRef = useRef<HTMLDivElement>(null);
  const pathGlowRef = useRef<SVGPathElement>(null);
  const pathSoftRef = useRef<SVGPathElement>(null);
  const pathMainRef = useRef<SVGPathElement>(null);
  const pathCoreRef = useRef<SVGPathElement>(null);""",
        1,
    )
    print("SAFETY path refs")

p.write_text(s)
print("LoginScene braces", s.count("{") - s.count("}"))
print("LOGIN_HERO_TRAIL_V5 done")
