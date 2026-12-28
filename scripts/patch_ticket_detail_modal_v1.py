#!/usr/bin/env python3
"""Ticket detail: popup glass modal + customer image attachment gallery."""
from pathlib import Path

p = Path('src/components/TicketDetail.tsx')
if not p.exists() or p.stat().st_size < 5000:
    print('TicketDetail skip')
    raise SystemExit(0)

s = p.read_text()
if 'TICKET_DETAIL_MODAL_V1' in s and 'Image previews' in s:
    print('already')
    raise SystemExit(0)

old_open = '''  return (
    <>
    <div className="ticket-detail-page w-full max-w-5xl mx-auto space-y-4 pb-8">
      <div className="flex flex-wrap items-center gap-3">
        <button
          type="button"
          onClick={onClose}
          className="inline-flex items-center gap-1.5 text-sm font-medium px-3 py-2 rounded-lg border border-slate-200 dark:border-white/15 bg-white/80 dark:bg-white/5 text-slate-700 dark:text-slate-200 hover:bg-white dark:hover:bg-white/10 transition-colors"
        >
          <ArrowLeft size={16} />
          Back to Tickets
        </button>
        <div className="text-xs font-mono text-slate-500 dark:text-slate-400">{ticket.id}</div>
        {((ticket.tags || []).includes('unread') || ticket.status === 'new') && (
          <span className="ticket-new-badge text-[9px] font-bold uppercase tracking-wider px-1.5 py-0.5 rounded">New</span>
        )}
      </div>

      <div className="ticket-detail-panel rounded-2xl border border-slate-200 dark:border-white/10 shadow-sm overflow-hidden">
'''

new_open = '''  return (
    <>
    {/* TICKET_DETAIL_MODAL_V1 — glass popup; theme-aware transparent card, solid text */}
    <div
      className="fixed inset-0 z-[70] flex items-start sm:items-center justify-center p-3 sm:p-5 overflow-y-auto bg-slate-900/40 dark:bg-black/55 backdrop-blur-[3px]"
      onClick={onClose}
      role="dialog"
      aria-modal="true"
      aria-label="Ticket details"
    >
      <div
        className="ticket-detail-page relative w-full max-w-3xl my-4 sm:my-6 max-h-[min(92vh,920px)] overflow-y-auto space-y-4 rounded-2xl border border-slate-200/70 dark:border-white/15 bg-white/75 dark:bg-zinc-950/60 backdrop-blur-xl shadow-2xl shadow-black/25 p-4 sm:p-5 text-slate-900 dark:text-zinc-50"
        onClick={(e) => e.stopPropagation()}
      >
      <div className="flex flex-wrap items-center gap-3">
        <button
          type="button"
          onClick={onClose}
          className="inline-flex items-center gap-1.5 text-sm font-medium px-3 py-2 rounded-lg border border-slate-300/80 dark:border-white/20 bg-white/90 dark:bg-white/10 text-slate-800 dark:text-zinc-100 hover:bg-white dark:hover:bg-white/15 transition-colors"
        >
          <ArrowLeft size={16} />
          Close
        </button>
        <div className="text-xs font-mono text-slate-600 dark:text-zinc-300">{ticket.id}</div>
        {((ticket.tags || []).includes('unread') || ticket.status === 'new') && (
          <span className="ticket-new-badge text-[9px] font-bold uppercase tracking-wider px-1.5 py-0.5 rounded">New</span>
        )}
      </div>

      <div className="ticket-detail-panel rounded-2xl border border-slate-200/60 dark:border-white/10 bg-white/50 dark:bg-black/20 overflow-hidden">
'''

if 'TICKET_DETAIL_MODAL_V1' in s:
    print('modal present, skip open/close')
elif old_open not in s:
    if 'ticket-detail-page w-full max-w-5xl' not in s:
        print('open pattern miss')
        raise SystemExit(1)
    s = s.replace(
        '<div className="ticket-detail-page w-full max-w-5xl mx-auto space-y-4 pb-8">',
        '''{/* TICKET_DETAIL_MODAL_V1 */}
    <div
      className="fixed inset-0 z-[70] flex items-start sm:items-center justify-center p-3 sm:p-5 overflow-y-auto bg-slate-900/40 dark:bg-black/55 backdrop-blur-[3px]"
      onClick={onClose}
      role="dialog"
      aria-modal="true"
    >
      <div
        className="ticket-detail-page relative w-full max-w-3xl my-4 sm:my-6 max-h-[min(92vh,920px)] overflow-y-auto space-y-4 rounded-2xl border border-slate-200/70 dark:border-white/15 bg-white/75 dark:bg-zinc-950/60 backdrop-blur-xl shadow-2xl p-4 sm:p-5 text-slate-900 dark:text-zinc-50"
        onClick={(e) => e.stopPropagation()}
      >''',
        1,
    )
    s = s.replace(
        'ticket-detail-panel rounded-2xl border border-slate-200 dark:border-white/10 shadow-sm overflow-hidden',
        'ticket-detail-panel rounded-2xl border border-slate-200/60 dark:border-white/10 bg-white/50 dark:bg-black/20 overflow-hidden',
        1,
    )
    print('soft open')
elif 'TICKET_DETAIL_MODAL_V1' not in s:
    s = s.replace(old_open, new_open, 1)
    print('open replaced')

old_close = '''        </div>
      </div>
    </div>

      {showSaved && ('''

new_close = '''        </div>
      </div>
    </div>
    </div>

      {showSaved && ('''

if 'TICKET_DETAIL_MODAL_V1' not in Path('src/components/TicketDetail.tsx').read_text() if False else True:
    pass

if old_close in s and s.count('TICKET_DETAIL_MODAL_V1') >= 0:
    # only close if we still need an extra wrapper div
    if old_close in s and s[s.find('ticket-detail-page'):s.find('{showSaved')].count('<div') > s[s.find('ticket-detail-page'):s.find('{showSaved')].count('</div'):
        s = s.replace(old_close, new_close, 1)
        print('close replaced')
    elif old_close in s and 'TICKET_DETAIL_MODAL_V1' in s:
        # ensure one overlay close
        if new_close not in s and old_close in s:
            # if modal open was applied, need close
            before = s.split('{showSaved', 1)[0]
            if before.rstrip().endswith('</div>\n    </div>') is False and 'fixed inset-0' in before:
                s = s.replace(old_close, new_close, 1)
                print('close replaced')
            else:
                print('close ok')
    else:
        print('close skip')

# Customer image attachment gallery
old_att = """            <div className=\"space-y-1.5\">
              {(ticket.attachments || []).length === 0 && <p className=\"text-xs text-slate-400\">No attachments</p>}
              {(ticket.attachments || []).map((a) => (
                <div key={a.id} className=\"flex items-center gap-2 text-sm bg-slate-50 rounded-lg px-3 py-2\">
                  <div className=\"min-w-0 flex-1\">
                    <div className=\"font-medium text-slate-800 truncate\">{a.name}</div>
                    <div className=\"text-[10px] text-slate-400\">{(a.size / 1024).toFixed(1)} KB · {a.uploaded_by || 'Unknown'}</div>
                  </div>
                  <a href={a.url} download={a.name} target=\"_blank\" rel=\"noreferrer\" className=\"p-1 text-slate-400 hover:text-sky-600\"><Download size={14} /></a>
                  <button type=\"button\" onClick={() => removeAttachment(a.id)} className=\"p-1 text-slate-400 hover:text-rose-600\"><Trash2 size={14} /></button>
                </div>
              ))}
            </div>"""

new_att = """            <div className=\"space-y-3\">
              {(ticket.attachments || []).length === 0 && (
                <p className=\"text-xs text-slate-600 dark:text-slate-400\">No attachments from the customer yet.</p>
              )}
              {/* Image previews — customer photos / screenshots */}
              {(ticket.attachments || []).some((a) =>
                (a.mime || '').startsWith('image/') || /\\.(png|jpe?g|gif|webp|bmp|svg)$/i.test(a.name || '')
              ) && (
                <div className=\"grid grid-cols-2 sm:grid-cols-3 gap-2\">
                  {(ticket.attachments || [])
                    .filter((a) =>
                      (a.mime || '').startsWith('image/') || /\\.(png|jpe?g|gif|webp|bmp|svg)$/i.test(a.name || '')
                    )
                    .map((a) => (
                      <a
                        key={`img-${a.id}`}
                        href={a.url}
                        target=\"_blank\"
                        rel=\"noreferrer\"
                        className=\"group relative aspect-square rounded-xl overflow-hidden border border-white/20 dark:border-white/15 bg-black/20\"
                        title={a.name}
                      >
                        <img src={a.url} alt={a.name} className=\"w-full h-full object-cover\" />
                        <span className=\"absolute inset-x-0 bottom-0 bg-black/55 text-[10px] text-white px-1.5 py-1 truncate opacity-0 group-hover:opacity-100 transition-opacity\">
                          {a.name}
                        </span>
                      </a>
                    ))}
                </div>
              )}
              {(ticket.attachments || []).map((a) => (
                <div
                  key={a.id}
                  className=\"flex items-center gap-2 text-sm rounded-lg px-3 py-2 bg-white/50 dark:bg-white/5 border border-slate-200/80 dark:border-white/10\"
                >
                  <div className=\"min-w-0 flex-1\">
                    <div className=\"font-medium text-slate-900 dark:text-slate-100 truncate\">{a.name}</div>
                    <div className=\"text-[10px] text-slate-600 dark:text-slate-400\">
                      {(a.size / 1024).toFixed(1)} KB · {a.uploaded_by || 'Customer / agent'}
                      {a.mime ? ` · ${a.mime}` : ''}
                    </div>
                  </div>
                  <a href={a.url} download={a.name} target=\"_blank\" rel=\"noreferrer\" className=\"p-1 text-slate-500 hover:text-sky-500\">
                    <Download size={14} />
                  </a>
                  <button type=\"button\" onClick={() => removeAttachment(a.id)} className=\"p-1 text-slate-500 hover:text-rose-500\">
                    <Trash2 size={14} />
                  </button>
                </div>
              ))}
            </div>"""

if 'Image previews' not in s:
    if old_att in s:
        s = s.replace(old_att, new_att, 1)
        print('attachments gallery applied')
    else:
        print('WARN att pattern miss')

if 'document.body.style.overflow' not in s:
    marker = "  /* Clear New/unread indicator when agent opens the ticket */"
    inject = """  useEffect(() => {
    const prev = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    return () => { document.body.style.overflow = prev; };
  }, []);

"""
    if marker in s:
        s = s.replace(marker, inject + marker, 1)
        print('scroll lock')

bal = s.count('{') - s.count('}')
p.write_text(s)
print('braces', bal)
print('has modal', 'TICKET_DETAIL_MODAL_V1' in s or 'fixed inset-0 z-[70]' in s)
print('has gallery', 'Image previews' in s)
if bal != 0:
    raise SystemExit(f'brace imbalance {bal}')
print('patch_ticket_detail_modal_v1 done')
