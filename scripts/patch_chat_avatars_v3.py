#!/usr/bin/env python3
"""Emergency: never leave fetchCustomerAvatarByEmail / fetchAgentById calls without imports."""
from pathlib import Path
import re

def ensure_import(t: str, name: str, module: str = "../lib/chatAvatars") -> str:
    if not re.search(rf"import\s*\{{[^}}]*\b{name}\b", t):
        if f"from '{module}'" in t or f'from "{module}"' in t:
            t = re.sub(
                rf"import\s*\{{([^}}]+)\}}\s*from\s*['\"]{re.escape(module)}['\"]\s*;",
                lambda m: m.group(0) if name in m.group(1) else f"import {{ {m.group(1).strip()}, {name} }} from '{module}';",
                t,
                count=1,
            )
        elif "from '../lib/storage'" in t:
            t = t.replace(
                "import { uploadAttachment } from '../lib/storage';",
                f"import {{ uploadAttachment }} from '../lib/storage';\nimport {{ resolveChatAgent, resolveChatCustomer, {name} }} from '../lib/chatAvatars';",
            )
        elif "import AgentAvatar" in t:
            t = t.replace(
                "import AgentAvatar from './AgentAvatar';",
                f"import AgentAvatar from './AgentAvatar';\nimport {{ resolveChatAgent, resolveChatCustomer, {name} }} from '../lib/chatAvatars';",
            )
        else:
            t = f"import {{ {name} }} from '../lib/chatAvatars';\n" + t
    return t

p = Path("src/components/LiveChatPage.tsx")
if p.exists() and p.stat().st_size > 2000:
    t = p.read_text()
    if "fetchCustomerAvatarByEmail" in t:
        t = ensure_import(t, "fetchCustomerAvatarByEmail")
        if not re.search(r"import\s*\{[^}]*fetchCustomerAvatarByEmail", t):
            t = re.sub(
                r"\n\s*//\s*SOFT_CUSTOMER_AVATAR_V1[\s\S]*?}, \[selected\?\.customer_email, selected\?\.id\]\);",
                "\n",
                t,
                count=1,
            )
            t = re.sub(r"void fetchCustomerAvatarByEmail\([^)]*\)\.then\([^;]*;", "/* soft avatar disabled */", t)
            print("LC neutralized unsafe fetch calls")
        else:
            print("LC import ensured")
        p.write_text(t)

p = Path("src/components/PortalLiveChatView.tsx")
if p.exists() and p.stat().st_size > 2000:
    t = p.read_text()
    if "fetchAgentById" in t:
        t = ensure_import(t, "fetchAgentById")
        if "type AgentLike" not in t and "AgentLike" in t:
            t = t.replace(
                "fetchAgentById } from '../lib/chatAvatars'",
                "fetchAgentById, type AgentLike } from '../lib/chatAvatars'",
            )
            t = t.replace(
                'fetchAgentById } from "../lib/chatAvatars"',
                'fetchAgentById, type AgentLike } from "../lib/chatAvatars"',
            )
        if not re.search(r"import\s*\{[^}]*fetchAgentById", t):
            t = re.sub(
                r"\n\s*//\s*SOFT_AGENT_FETCH_V1[\s\S]*?claimAgent\?\.name\]\);",
                "\n",
                t,
                count=1,
            )
            print("PLV removed unsafe soft fetch")
        else:
            print("PLV import ensured")
        p.write_text(t)

print("patch_chat_avatars_v3 done")
