#!/usr/bin/env python3
"""Loosen AccountProfilePanel updateProfile prop type for AuthContext compatibility."""
from pathlib import Path
p = Path("src/components/AccountProfilePanel.tsx")
if not p.exists():
    print("no panel")
    raise SystemExit(0)
s = p.read_text()
old = """  updateProfile: (data: {
    nickname?: string;
    phone?: string;
    job_title?: string;
    avatar_url?: string | null;
    branch?: string;
  }) => Promise<void>;"""
new = """  updateProfile: (data: Record<string, unknown>) => Promise<void>;"""
if old in s:
    p.write_text(s.replace(old, new, 1))
    print("AccountProfilePanel prop type loosened")
elif "Record<string, unknown>" in s and "updateProfile" in s:
    print("already loose")
else:
    print("pattern not found — leave as is")
