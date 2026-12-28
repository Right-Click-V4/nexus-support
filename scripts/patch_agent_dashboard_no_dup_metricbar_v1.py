#!/usr/bin/env python3
"""Dashboard must not render MetricBar — AgentShell already has one."""
from pathlib import Path

p = Path("src/components/Dashboard.tsx")
if not p.exists():
    raise SystemExit(0)

s = p.read_text()
if "<MetricBar" not in s and "MetricBar" not in s:
    print("Dashboard already clean")
    raise SystemExit(0)

# Rewrite to clean layout
p.write_text(
    "import TicketPulse from './TicketPulse';\n"
    "import ChannelMix from './ChannelMix';\n"
    "import Distribution from './Distribution';\n"
    "import MyQueue from './MyQueue';\n"
    "import TeamStatus from './TeamStatus';\n"
    "\n"
    "/** Overview grid only — MetricBar lives in AgentShell so it is not doubled. */\n"
    "export default function Dashboard() {\n"
    "  return (\n"
    "    <div className=\"space-y-5 p-4 md:p-5\">\n"
    "      <div className=\"grid grid-cols-1 xl:grid-cols-3 gap-5\">\n"
    "        <div className=\"xl:col-span-2 space-y-5\">\n"
    "          <TicketPulse />\n"
    "          <MyQueue />\n"
    "        </div>\n"
    "        <div className=\"space-y-5\">\n"
    "          <ChannelMix />\n"
    "          <Distribution />\n"
    "          <TeamStatus />\n"
    "        </div>\n"
    "      </div>\n"
    "    </div>\n"
    "  );\n"
    "}\n"
)
print("Dashboard MetricBar removed")
