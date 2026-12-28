#!/usr/bin/env python3
"""EMERGENCY: force-restore all portal/agent critical source files from known-good SHAs.
Prevents PLACEHOLDER stubs from shipping and breaking PortalOrLogin / portals.
"""
from pathlib import Path
import urllib.request

BASE = "https://raw.githubusercontent.com/Right-Click-V4/nexus-support"

FILES = {
    "src/components/CustomerPortal.tsx": (
        50000,
        ["c3edde907e5e5be48439b7fea0df6dbe3dca6611"],
        ["export default function CustomerPortal", "PortalLiveChat"],
    ),
    "src/context/PlatformContext.tsx": (
        10000,
        ["e3a5fd3", "9da2fccde137836cea2c0651da8f808d1051f67e"],
        ["export function usePlatform"],
    ),
    "src/context/TicketContext.tsx": (
        10000,
        ["e3a5fd3", "c3b543f"],
        ["export function useTickets"],
    ),
    "src/components/LiveChatPage.tsx": (
        10000,
        ["24910bd", "25e8827f", "c3edde907e5e5be48439b7fea0df6dbe3dca6611"],
        ["export default"],
    ),
    "src/components/PortalLiveChat.tsx": (
        8000,
        ["c3edde907e5e5be48439b7fea0df6dbe3dca6611", "24910bd"],
        ["export default"],
    ),
    "src/components/PortalLiveChatView.tsx": (
        5000,
        ["24910bd", "c3edde907e5e5be48439b7fea0df6dbe3dca6611"],
        ["export"],
    ),
    "src/components/LoginPage.tsx": (
        12000,
        [
            "6a15e5bbd61dead1452de6571ce7eda6292323aa",
            "98403daa804373de7b00baeb57fdfd95acaa3ce5",
        ],
        ["CosmicFallBackground", "signIn"],
    ),
    "src/components/LoginScene.tsx": (
        8000,
        ["15ac9400593f7d093ee31bbbeb95e2cffc49fc29", "6a15e5bbd61dead1452de6571ce7eda6292323aa"],
        ["CosmicFallBackground"],
    ),
}


def fetch(sha: str, rel: str):
    url = f"{BASE}/{sha}/{rel}"
    try:
        with urllib.request.urlopen(url, timeout=40) as r:
            data = r.read().decode("utf-8", errors="replace")
        if len(data) < 200:
            return None
        if "PLACEHOLDER" in data[:120] or "SEE_LOCAL_FILE" in data[:120]:
            return None
        return data
    except Exception as e:
        print("fail", sha, rel, str(e)[:60])
        return None


def needs_restore(path: Path, min_size: int, needles) -> bool:
    if not path.exists():
        return True
    text = path.read_text(encoding="utf-8", errors="replace")
    if path.stat().st_size < min_size:
        return True
    if "PLACEHOLDER" in text[:200] or "SEE_LOCAL_FILE" in text[:200]:
        return True
    if not any(n in text for n in needles):
        return True
    return False


def main() -> None:
    for rel, (min_size, shas, needles) in FILES.items():
        path = Path(rel)
        if not needs_restore(path, min_size, needles):
            print(rel, "OK", path.stat().st_size)
            continue
        restored = False
        for sha in shas:
            data = fetch(sha, rel)
            if data and len(data) >= min_size and any(n in data for n in needles):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(data, encoding="utf-8")
                print(rel, "RESTORED", sha, len(data))
                restored = True
                break
        if not restored:
            print(rel, "FAILED")

    sac = Path("src/SystemAppCore.tsx")
    if sac.exists():
        t = sac.read_text(encoding="utf-8", errors="replace")
        if "function PortalOrLogin" not in t:
            print("WARN SystemAppCore missing function PortalOrLogin")
        else:
            print("OK PortalOrLogin defined")
        if "function AgentOrLogin" not in t:
            print("WARN missing AgentOrLogin")
        else:
            print("OK AgentOrLogin defined")

    print("restore_emergency_portals_v1 done")


if __name__ == "__main__":
    main()
