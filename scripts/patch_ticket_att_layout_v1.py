#!/usr/bin/env python3
"""TicketDetail: customer photos under Description; agent-only Attachments; zoom lightbox."""
from pathlib import Path
p = Path("src/components/TicketDetail.tsx")
if not p.exists() or p.stat().st_size < 5000:
    print("skip")
    raise SystemExit(0)
s = p.read_text()
if "Customer photos" in s and "lightboxZoom" in s and "agentAtts" in s:
    print("ticket att layout already")
    raise SystemExit(0)

if "lightboxZoom" not in s:
    s = s.replace(
        "  const [uploading, setUploading] = useState(false);\n  const fileRef = useRef<HTMLInputElement>(null);",
        """  const [uploading, setUploading] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);
  const [lightbox, setLightbox] = useState<{ url: string; name: string } | null>(null);
  const [lightboxZoom, setLightboxZoom] = useState(1);
  const isImageAtt = (a: TicketAttachment) =>
    (a.mime || '').startsWith('image/') || /\\.(png|jpe?g|gif|webp|bmp|svg)$/i.test(a.name || '');
  const isCustomerAtt = (a: TicketAttachment) => {
    const by = (a.uploaded_by || '').trim().toLowerCase();
    if (!by || by === 'customer') return true;
    const email = (ticket.customer_email || '').trim().toLowerCase();
    const name = (ticket.customer_name || '').trim().toLowerCase();
    if (email && by === email) return true;
    if (name && by === name) return true;
    if (by.includes('@')) return true;
    return false;
  };
  const customerAtts = (ticket.attachments || []).filter(isCustomerAtt);
  const agentAtts = (ticket.attachments || []).filter((a) => !isCustomerAtt(a));
  const openLightbox = (url: string, name: string) => {
    setLightboxZoom(1);
    setLightbox({ url, name });
  };""",
        1,
    )
    print("state+helpers")

old_desc = """          <div>
            <div className=\"text-xs font-medium text-slate-400 uppercase mb-1\">Description</div>
            <p className=\"text-sm text-slate-700 whitespace-pre-wrap\">{ticket.description || 'No description provided.'}</p>
          </div>"""
new_desc = """          <div>
            <div className=\"text-xs font-medium text-slate-400 uppercase mb-1\">Description</div>
            <p className=\"text-sm text-slate-700 dark:text-slate-200 whitespace-pre-wrap\">{ticket.description || 'No description provided.'}</p>
            {customerAtts.filter(isImageAtt).length > 0 && (
              <div className=\"mt-3\">
                <div className=\"text-[10px] font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400 mb-2\">Customer photos</div>
                <div className=\"grid grid-cols-2 sm:grid-cols-3 gap-2\">
                  {customerAtts.filter(isImageAtt).map((a) => (
                    <button key={`c-img-${a.id}`} type=\"button\" onClick={() => openLightbox(a.url, a.name)} className=\"group relative aspect-square rounded-xl overflow-hidden border border-slate-200/80 dark:border-white/15 bg-black/20 text-left\" title={a.name}>
                      <img src={a.url} alt={a.name} className=\"w-full h-full object-cover\" />
                      <span className=\"absolute inset-x-0 bottom-0 bg-black/55 text-[10px] text-white px-1.5 py-1 truncate opacity-0 group-hover:opacity-100 transition-opacity\">{a.name}</span>
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>"""
if old_desc in s:
    s = s.replace(old_desc, new_desc, 1)
    print("desc")
elif "Customer photos" not in s:
    needle = "{ticket.description || 'No description provided.'}</p>"
    if needle in s:
        s = s.replace(needle, needle + """
            {customerAtts.filter(isImageAtt).length > 0 && (
              <div className=\"mt-3\">
                <div className=\"text-[10px] font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400 mb-2\">Customer photos</div>
                <div className=\"grid grid-cols-2 sm:grid-cols-3 gap-2\">
                  {customerAtts.filter(isImageAtt).map((a) => (
                    <button key={`c-img-${a.id}`} type=\"button\" onClick={() => openLightbox(a.url, a.name)} className=\"group relative aspect-square rounded-xl overflow-hidden border border-slate-200/80 dark:border-white/15 bg-black/20 text-left\" title={a.name}>
                      <img src={a.url} alt={a.name} className=\"w-full h-full object-cover\" />
                    </button>
                  ))}
                </div>
              </div>
            )}""", 1)
        print("desc soft")

if "agentAtts.length === 0" not in s:
    att_label = s.find("Attachments")
    if att_label > 0:
        region_start = s.find("<div className=\"space-y-", att_label)
        if region_start < 0:
            region_start = s.find("<div className=\"space-y-1.5\">", att_label)
        region_end = s.find("\n          </div>\n\n          <hr", region_start)
        if region_start > 0 and region_end > region_start:
            new_block = """            <div className=\"space-y-3\">
              {agentAtts.length === 0 && (
                <p className=\"text-xs text-slate-600 dark:text-slate-400\">No agent files yet. Use + Add file to attach files for this ticket.</p>
              )}
              {agentAtts.filter(isImageAtt).length > 0 && (
                <div className=\"grid grid-cols-2 sm:grid-cols-3 gap-2\">
                  {agentAtts.filter(isImageAtt).map((a) => (
                    <button key={`a-img-${a.id}`} type=\"button\" onClick={() => openLightbox(a.url, a.name)} className=\"group relative aspect-square rounded-xl overflow-hidden border border-white/20 dark:border-white/15 bg-black/20 text-left\" title={a.name}>
                      <img src={a.url} alt={a.name} className=\"w-full h-full object-cover\" />
                    </button>
                  ))}
                </div>
              )}
              {agentAtts.map((a) => (
                <div key={a.id} className=\"flex items-center gap-2 text-sm rounded-lg px-3 py-2 bg-white/50 dark:bg-white/5 border border-slate-200/80 dark:border-white/10\">
                  <div className=\"min-w-0 flex-1\">
                    <div className=\"font-medium text-slate-900 dark:text-slate-100 truncate\">{a.name}</div>
                    <div className=\"text-[10px] text-slate-600 dark:text-slate-400\">{(a.size / 1024).toFixed(1)} KB · {a.uploaded_by || 'Agent'}{a.mime ? ` · ${a.mime}` : ''}</div>
                  </div>
                  {isImageAtt(a) ? (
                    <button type=\"button\" onClick={() => openLightbox(a.url, a.name)} className=\"p-1 text-slate-500 hover:text-sky-500 text-xs font-medium\">View</button>
                  ) : (
                    <a href={a.url} download={a.name} className=\"p-1 text-slate-500 hover:text-sky-500\"><Download size={14} /></a>
                  )}
                  <button type=\"button\" onClick={() => removeAttachment(a.id)} className=\"p-1 text-slate-500 hover:text-rose-500\"><Trash2 size={14} /></button>
                </div>
              ))}
            </div>"""
            s = s[:region_start] + new_block + s[region_end:]
            print("agent att section")

if 'aria-label="Image preview"' not in s and "lightbox &&" not in s:
    lb = """
      {lightbox && (
        <div className=\"fixed inset-0 z-[90] flex flex-col items-center justify-center bg-black/80 p-4\" onClick={() => setLightbox(null)} role=\"dialog\" aria-modal=\"true\" aria-label=\"Image preview\">
          <div className=\"mb-3 flex items-center gap-2\" onClick={(e) => e.stopPropagation()}>
            <button type=\"button\" className=\"px-3 py-1.5 rounded-lg bg-white/15 text-white text-sm hover:bg-white/25\" onClick={() => setLightboxZoom((z) => Math.max(0.5, +(z - 0.25).toFixed(2)))}>Zoom −</button>
            <span className=\"text-white/90 text-xs tabular-nums min-w-[3.5rem] text-center\">{Math.round(lightboxZoom * 100)}%</span>
            <button type=\"button\" className=\"px-3 py-1.5 rounded-lg bg-white/15 text-white text-sm hover:bg-white/25\" onClick={() => setLightboxZoom((z) => Math.min(4, +(z + 0.25).toFixed(2)))}>Zoom +</button>
            <button type=\"button\" className=\"px-3 py-1.5 rounded-lg bg-white/15 text-white text-sm hover:bg-white/25\" onClick={() => setLightboxZoom(1)}>Reset</button>
            <button type=\"button\" className=\"ml-2 px-3 py-1.5 rounded-lg bg-white/15 text-white text-sm hover:bg-white/25\" onClick={() => setLightbox(null)}>Close</button>
          </div>
          <div className=\"max-w-[95vw] max-h-[80vh] overflow-auto rounded-xl\" onClick={(e) => e.stopPropagation()}>
            <img src={lightbox.url} alt={lightbox.name} style={{ transform: `scale(${lightboxZoom})`, transformOrigin: 'center center' }} className=\"max-w-[90vw] max-h-[75vh] object-contain transition-transform duration-150\" />
          </div>
          <p className=\"mt-2 text-xs text-white/70 truncate max-w-md\">{lightbox.name}</p>
        </div>
      )}
"""
    if "\n      {showSaved && (" in s:
        s = s.replace("\n      {showSaved && (", lb + "\n      {showSaved && (", 1)
        print("lightbox")

bal = s.count("{") - s.count("}")
p.write_text(s)
print("braces", bal)
print("done", "Customer photos" in s, "agentAtts" in s)
if bal != 0:
    raise SystemExit(f"brace {bal}")
