#!/usr/bin/env python3
"""MetricBar only on Overview (Dashboard). Remove from AgentShell chrome."""
from pathlib import Path

dash = Path("src/components/Dashboard.tsx")
if dash.exists():
    d = dash.read_text()
    if "<MetricBar" not in d:
        dash.write_text(
            "import MetricBar from './MetricBar';\n"
            "import TicketPulse from './TicketPulse';\n"
            "import ChannelMix from './ChannelMix';\n"
            "import Distribution from './Distribution';\n"
            "import MyQueue from './MyQueue';\n"
            "import TeamStatus from './TeamStatus';\n"
            "\n"
            "/** Overview only: MetricBar lives here, not in the global AgentShell chrome. */\n"
            "export default function Dashboard() {\n"
            "  return (\n"
            "    <div className=\"space-y-5 p-4 md:p-5\">\n"
            "      <MetricBar />\n"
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
        print("Dashboard MetricBar restored")
    else:
        print("Dashboard already has MetricBar")

sac = Path("src/SystemAppCore.tsx")
if sac.exists():
    s = sac.read_text()
    changed = False
    if "function AgentShell" in s and "<MetricBar" in s:
        start = s.find("function AgentShell")
        end = s.find("export function PortalShell", start)
        if end < 0:
            end = s.find("function PortalShell", start)
        if end < 0:
            end = len(s)
        head, mid, tail = s[:start], s[start:end], s[end:]
        if "<MetricBar />" in mid:
            mid = mid.replace("<MetricBar />\n", "").replace("<MetricBar />", "")
            changed = True
            print("removed MetricBar from AgentShell region")
        s = head + mid + tail
    if changed:
        if "<MetricBar" not in s:
            s = s.replace("import MetricBar from './components/MetricBar';\n", "")
        sac.write_text(s)
    print("SAC braces", s.count("{") - s.count("}"))
print("patch_agent_dashboard_metric_overview_only_v1 done")
