#!/usr/bin/env python3
"""Ensure pathGlowRef/pathSoftRef/pathMainRef/pathCoreRef are declared with useRef."""
from pathlib import Path

p = Path("src/components/LoginScene.tsx")
if not p.exists() or p.stat().st_size < 2000:
    raise SystemExit(0)
s = p.read_text()
if "pathGlowRef = useRef" in s and "pathMainRef = useRef" in s:
    print("trail refs already declared")
    raise SystemExit(0)

inject = """  const pathGlowRef = useRef<SVGPathElement>(null);
  const pathSoftRef = useRef<SVGPathElement>(null);
  const pathMainRef = useRef<SVGPathElement>(null);
  const pathCoreRef = useRef<SVGPathElement>(null);
"""

if "const pilotRef = useRef<HTMLDivElement>(null);" in s:
    s = s.replace(
        "const pilotRef = useRef<HTMLDivElement>(null);",
        "const pilotRef = useRef<HTMLDivElement>(null);\n" + inject,
        1,
    )
    print("injected after pilotRef")
elif "const stageRef = useRef<HTMLDivElement>(null);" in s:
    s = s.replace(
        "const stageRef = useRef<HTMLDivElement>(null);",
        "const stageRef = useRef<HTMLDivElement>(null);\n" + inject,
        1,
    )
    print("injected after stageRef")
else:
    print("FAIL no injection point")
    raise SystemExit(1)

p.write_text(s)
print("braces", s.count("{") - s.count("}"))
print("trail refs fix done")
