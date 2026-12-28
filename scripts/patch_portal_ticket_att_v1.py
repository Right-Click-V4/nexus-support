#!/usr/bin/env python3
"""Customer Portal My Tickets: agent attachments + image zoom lightbox (valid JSX)."""
from pathlib import Path
import re
p = Path("src/components/CustomerPortal.tsx")
if not p.exists() or p.stat().st_size < 50000:
    print("skip CP")
    raise SystemExit(0)
s = p.read_text()
if "From support" in s and "imgLightboxZoom" in s and "imgLightbox &&" in s:
    bad = "    </div>\n      {imgLightbox &&"
    if bad not in s:
        print("portal ticket att already")
        raise SystemExit(0)
    print("fixing bad lightbox placement")

if "imgLightbox" not in s:
    anchor = "  const [attachPreview, setAttachPreview] = useState<{ name: string; size: number; mime: string; url: string } | null>(null);"
    if anchor in s:
        s = s.replace(anchor, anchor + "\n  const [imgLightbox, setImgLightbox] = useState<{ url: string; name: string } | null>(null);\n  const [imgLightboxZoom, setImgLightboxZoom] = useState(1);", 1)
        print("state")

# Remove any broken outer lightbox
s = re.sub(r"\n      \{imgLightbox && \(\n.*?\n      \)\}", "", s, count=1, flags=re.S)

idx = s.find('text-zinc-500">Attachments</div>')
if idx > 0 and "From support" not in s:
    start = s.rfind("{(t.attachments || []).length > 0 && (", 0, idx)
    end = s.find("</ul>", idx)
    end = s.find("</div>", end)
    end = s.find("\n", end) + 1
    while end < len(s) and s[end] in " \t\n":
        end += 1
    if s[end:end+2] == ")}":
        end += 2
    new = """{(() => {
                                      const atts = t.attachments || [];
                                      const isImg = (a: (typeof atts)[0]) => (a.mime || '').startsWith('image/') || /\\.(png|jpe?g|gif|webp|bmp|svg)$/i.test(a.name || '');
                                      const isCust = (a: (typeof atts)[0]) => {
                                        const by = (a.uploaded_by || '').trim().toLowerCase();
                                        if (!by || by === 'customer') return true;
                                        const email = (t.customer_email || accountEmail || '').trim().toLowerCase();
                                        if (email && by === email) return true;
                                        if (by.includes('@')) return true;
                                        return false;
                                      };
                                      const customer = atts.filter(isCust);
                                      const agent = atts.filter((a) => !isCust(a));
                                      if (!atts.length) return null;
                                      return (
                                        <>
                                          {customer.filter(isImg).length > 0 && (
                                            <div>
                                              <div className="text-[10px] font-semibold uppercase tracking-wide text-zinc-500 mb-2">Your photos</div>
                                              <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                                                {customer.filter(isImg).map((a) => (
                                                  <button key={a.id} type="button" onClick={() => { setImgLightboxZoom(1); setImgLightbox({ url: a.url, name: a.name }); }} className="relative aspect-square rounded-xl overflow-hidden border border-zinc-200 dark:border-white/15 bg-black/10">
                                                    <img src={a.url} alt={a.name} className="w-full h-full object-cover" />
                                                  </button>
                                                ))}
                                              </div>
                                            </div>
                                          )}
                                          {agent.length > 0 && (
                                            <div className="rounded-lg border border-zinc-200/60 dark:border-white/10 px-3.5 py-3 space-y-2">
                                              <div className="text-[10px] font-semibold uppercase tracking-wide text-zinc-500">From support</div>
                                              {agent.filter(isImg).length > 0 && (
                                                <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                                                  {agent.filter(isImg).map((a) => (
                                                    <button key={a.id} type="button" onClick={() => { setImgLightboxZoom(1); setImgLightbox({ url: a.url, name: a.name }); }} className="relative aspect-square rounded-xl overflow-hidden border border-zinc-200 dark:border-white/15 bg-black/10">
                                                      <img src={a.url} alt={a.name} className="w-full h-full object-cover" />
                                                    </button>
                                                  ))}
                                                </div>
                                              )}
                                              <ul className="space-y-1.5">
                                                {agent.map((a) => (
                                                  <li key={a.id} className="flex flex-wrap items-center gap-2 text-sm">
                                                    <span className="font-medium text-zinc-800 dark:text-zinc-100 truncate">{a.name}</span>
                                                    <span className="text-[10px] text-zinc-400">{a.size ? `${Math.round(a.size / 1024)} KB` : ''} · {a.uploaded_by || 'Agent'}</span>
                                                    {isImg(a) ? (
                                                      <button type="button" className="text-xs text-sky-600 dark:text-sky-400" onClick={() => { setImgLightboxZoom(1); setImgLightbox({ url: a.url, name: a.name }); }}>View</button>
                                                    ) : (
                                                      <a href={a.url} download={a.name} className="text-xs text-sky-600 dark:text-sky-400">Download</a>
                                                    )}
                                                  </li>
                                                ))}
                                              </ul>
                                            </div>
                                          )}
                                        </>
                                      );
                                    })()}"""
    if start >= 0:
        s = s[:start] + new + s[end:]
        print("att block")

lb = """
      {imgLightbox && (
        <div className="fixed inset-0 z-[90] flex flex-col items-center justify-center bg-black/80 p-4" onClick={() => setImgLightbox(null)} role="dialog" aria-modal="true">
          <div className="mb-3 flex items-center gap-2" onClick={(e) => e.stopPropagation()}>
            <button type="button" className="px-3 py-1.5 rounded-lg bg-white/15 text-white text-sm" onClick={() => setImgLightboxZoom((z) => Math.max(0.5, +(z - 0.25).toFixed(2)))}>Zoom −</button>
            <span className="text-white/90 text-xs tabular-nums min-w-[3.5rem] text-center">{Math.round(imgLightboxZoom * 100)}%</span>
            <button type="button" className="px-3 py-1.5 rounded-lg bg-white/15 text-white text-sm" onClick={() => setImgLightboxZoom((z) => Math.min(4, +(z + 0.25).toFixed(2)))}>Zoom +</button>
            <button type="button" className="px-3 py-1.5 rounded-lg bg-white/15 text-white text-sm" onClick={() => setImgLightboxZoom(1)}>Reset</button>
            <button type="button" className="ml-2 px-3 py-1.5 rounded-lg bg-white/15 text-white text-sm" onClick={() => setImgLightbox(null)}>Close</button>
          </div>
          <div className="max-w-[95vw] max-h-[80vh] overflow-auto rounded-xl" onClick={(e) => e.stopPropagation()}>
            <img src={imgLightbox.url} alt={imgLightbox.name} style={{ transform: `scale(${imgLightboxZoom})`, transformOrigin: 'center center' }} className="max-w-[90vw] max-h-[75vh] object-contain transition-transform duration-150" />
          </div>
          <p className="mt-2 text-xs text-white/70 truncate max-w-md">{imgLightbox.name}</p>
        </div>
      )}
"""
if "imgLightbox &&" not in s:
    for old_close, new_close in [
        ("        </main>\n      </div>\n    </div>\n\n  );", "        </main>\n      </div>\n" + lb + "    </div>\n\n  );"),
        ("        </main>\n      </div>\n    </div>\n  );", "        </main>\n      </div>\n" + lb + "    </div>\n  );"),
    ]:
        if old_close in s:
            s = s.replace(old_close, new_close, 1)
            print("lightbox inside root")
            break
    else:
        print("WARN lightbox insert miss")

bal = s.count("{") - s.count("}")
p.write_text(s)
print("braces", bal)
if bal != 0:
    raise SystemExit(f"brace {bal}")
print("patch_portal_ticket_att_v1 done", "From support" in s, "imgLightbox" in s)
