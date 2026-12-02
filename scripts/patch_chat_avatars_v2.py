#!/usr/bin/env python3
"""v2 safety net: ensure fetchCustomerAvatarByEmail / fetchAgentById are imported if used."""
from pathlib import Path
import re

p = Path("src/components/LiveChatPage.tsx")
if p.exists() and p.stat().st_size > 5000:
    t = p.read_text()
    changed = False
    uses_fetch = "fetchCustomerAvatarByEmail" in t
    has_import = re.search(r"import\s*\{[^}]*fetchCustomerAvatarByEmail[^}]*\}\s*from\s*['\"]\.\./lib/chatAvatars['\"]", t)
    if uses_fetch and not has_import:
        if "from '../lib/chatAvatars'" in t:
            t = t.replace(
                "import { resolveChatAgent, resolveChatCustomer } from '../lib/chatAvatars';",
                "import { resolveChatAgent, resolveChatCustomer, fetchCustomerAvatarByEmail } from '../lib/chatAvatars';",
            )
            if not re.search(r"import\s*\{[^}]*fetchCustomerAvatarByEmail", t):
                t = re.sub(
                    r"import\s*\{([^}]+)\}\s*from\s*['\"]\.\./lib/chatAvatars['\"]\s*;",
                    lambda m: (
                        m.group(0)
                        if "fetchCustomerAvatarByEmail" in m.group(1)
                        else f"import {{ {m.group(1).strip()}, fetchCustomerAvatarByEmail }} from '../lib/chatAvatars';"
                    ),
                    t,
                    count=1,
                )
        elif "from '../lib/storage'" in t:
            t = t.replace(
                "import { uploadAttachment } from '../lib/storage';",
                "import { uploadAttachment } from '../lib/storage';\nimport { resolveChatAgent, resolveChatCustomer, fetchCustomerAvatarByEmail } from '../lib/chatAvatars';\nimport AgentAvatar from './AgentAvatar';",
            )
        else:
            t = "import { resolveChatAgent, resolveChatCustomer, fetchCustomerAvatarByEmail } from '../lib/chatAvatars';\n" + t
        changed = True
        print("LC fixed missing fetchCustomerAvatarByEmail import")
    if "fetchCustomerAvatarByEmail" in t and not re.search(r"import\s*\{[^}]*fetchCustomerAvatarByEmail", t):
        t2 = re.sub(
            r"\n\s*// SOFT_CUSTOMER_AVATAR_V1[\s\S]*?}, \[selected\?\.customer_email, selected\?\.id\]\);",
            "\n",
            t,
            count=1,
        )
        if t2 != t:
            t = t2
            changed = True
            print("LC removed unsafe soft fetch")
    if changed:
        p.write_text(t)
        print("LiveChatPage v2 safety applied")
    else:
        print("LiveChatPage v2 ok")

p = Path("src/components/PortalLiveChatView.tsx")
if p.exists() and p.stat().st_size > 3000:
    t = p.read_text()
    changed = False
    if "fetchAgentById" in t and not re.search(r"import\s*\{[^}]*fetchAgentById", t):
        if "from '../lib/chatAvatars'" in t:
            t = re.sub(
                r"import\s*\{([^}]+)\}\s*from\s*['\"]\.\./lib/chatAvatars['\"]\s*;",
                lambda m: (
                    m.group(0)
                    if "fetchAgentById" in m.group(1)
                    else f"import {{ {m.group(1).strip()}, fetchAgentById, type AgentLike }} from '../lib/chatAvatars';"
                ),
                t,
                count=1,
            )
        else:
            t = t.replace(
                "import AgentAvatar from './AgentAvatar';",
                "import AgentAvatar from './AgentAvatar';\nimport { resolveChatAgent, resolveChatCustomer, fetchAgentById, type AgentLike } from '../lib/chatAvatars';",
            )
        changed = True
        print("PLV fixed missing fetchAgentById import")
    if "fetchAgentById" in t and not re.search(r"import\s*\{[^}]*fetchAgentById", t):
        t2 = re.sub(
            r"\n\s*// SOFT_AGENT_FETCH_V1[\s\S]*?}, \[\(conversation as \{ agent_id\?: string \} \| null\)\?\.agent_id, claimAgent\?\.avatar_url, claimAgent\?\.name\]\);",
            "\n",
            t,
            count=1,
        )
        if t2 != t:
            t = t2
            changed = True
            print("PLV removed unsafe soft fetch")
    if changed:
        p.write_text(t)
        print("PortalLiveChatView v2 safety applied")
    else:
        print("PortalLiveChatView v2 ok")

print("patch_chat_avatars_v2 done")
