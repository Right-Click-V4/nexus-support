#!/usr/bin/env python3
import base64, zlib
from pathlib import Path
B64 = """PLACEHOLDER_TOO_LARGE_USE_ARTIFACT"""
Path('src/components/PortalLiveChatView.tsx').parent.mkdir(parents=True, exist_ok=True)
Path('src/components/PortalLiveChatView.tsx').write_bytes(zlib.decompress(base64.b64decode(B64)))
print('src/components/PortalLiveChatView.tsx', Path('src/components/PortalLiveChatView.tsx').stat().st_size)
