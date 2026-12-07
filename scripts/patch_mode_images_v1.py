#!/usr/bin/env python3
"""Wire custom maintenance/404 images from branding. MODE_IMAGES_V1"""
from pathlib import Path
import re

p = Path('src/components/MaintenanceScreen.tsx')
if p.exists():
    t = p.read_text(encoding='utf-8')
    if 'maintenanceImageUrl' not in t:
        if "from '../context/BrandingContext'" not in t:
            t = "import { useBranding } from '../context/BrandingContext';\n" + t
        if "from '../lib/branding'" not in t and 'DEFAULT_BRANDING' not in t:
            t = "import { DEFAULT_BRANDING } from '../lib/branding';\n" + t
        t = t.replace(
            "const src = `${import.meta.env.BASE_URL}maintenance.jpg`;",
            "const DEFAULT_MAINT_SRC = `${import.meta.env.BASE_URL || '/'}maintenance.jpg`;",
        )
        t = t.replace(
            "const src = `${import.meta.env.BASE_URL || '/'}maintenance.jpg`;",
            "const DEFAULT_MAINT_SRC = `${import.meta.env.BASE_URL || '/'}maintenance.jpg`;",
        )
        if 'const { branding } = useBranding()' not in t:
            t = re.sub(
                r'(export default function MaintenanceScreen\([^)]*\)\s*\{)',
                r"\1\n  const { branding } = useBranding();\n  const src = (branding.maintenanceImageUrl || '').trim() || DEFAULT_MAINT_SRC;\n",
                t,
                count=1,
            )
        if 'DEFAULT_MAINT_SRC' not in t:
            t = "const DEFAULT_MAINT_SRC = `${import.meta.env.BASE_URL || '/'}maintenance.jpg`;\n" + t
        p.write_text(t)
        print('MaintenanceScreen patched')
    else:
        print('MaintenanceScreen already')

p = Path('src/components/NotFoundScreen.tsx')
if p.exists():
    t = p.read_text(encoding='utf-8')
    if 'site404ImageUrl' not in t:
        if "from '../context/BrandingContext'" not in t:
            t = "import { useBranding } from '../context/BrandingContext';\n" + t
        t = t.replace(
            "const src = `${BASE}${encodeURIComponent('404_ Monsters Overran the Station.png')}`;",
            "const DEFAULT_404_SRC = `${BASE}${encodeURIComponent('404_ Monsters Overran the Station.png')}`;",
        )
        if 'const { branding } = useBranding()' not in t:
            t = re.sub(
                r'(export default function NotFoundScreen\([^)]*\)\s*\{)',
                r"\1\n  const { branding } = useBranding();\n  const src = (branding.site404ImageUrl || '').trim() || DEFAULT_404_SRC;\n",
                t,
                count=1,
            )
        p.write_text(t)
        print('NotFoundScreen patched')
    else:
        print('NotFoundScreen already')

p = Path('src/components/AdminFeaturesPage.tsx')
if p.exists():
    t = p.read_text(encoding='utf-8')
    if 'maintenanceImageUrl' not in t:
        t = t.replace(
            "const [maintenanceMessage, setMaintenanceMessage] = useState(branding.maintenanceMessage);",
            "const [maintenanceMessage, setMaintenanceMessage] = useState(branding.maintenanceMessage);\n  const [maintenanceImageUrl, setMaintenanceImageUrl] = useState(branding.maintenanceImageUrl || '');\n  const [site404ImageUrl, setSite404ImageUrl] = useState(branding.site404ImageUrl || '');",
        )
        t = t.replace(
            "setUploading] = useState<'logo' | 'favicon' | null>(null);",
            "setUploading] = useState<'logo' | 'favicon' | 'maint' | '404' | null>(null);",
        )
        t = t.replace(
            "setMaintenanceMessage(branding.maintenanceMessage);\n  }, [branding]);",
            "setMaintenanceMessage(branding.maintenanceMessage);\n    setMaintenanceImageUrl(branding.maintenanceImageUrl || '');\n    setSite404ImageUrl(branding.site404ImageUrl || '');\n  }, [branding]);",
        )
        section = '''
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-4">
        <div className="text-sm font-semibold text-slate-900">Maintenance &amp; 404 images</div>
        <p className="text-sm text-slate-500">Upload custom artwork for maintenance and 404 screens.</p>
        <div className="grid sm:grid-cols-2 gap-4">
          <div className="space-y-2">
            <label className="text-xs text-slate-500">Maintenance image</label>
            {maintenanceImageUrl ? <img src={maintenanceImageUrl} alt="" className="h-28 object-contain rounded-lg border" /> : null}
            <label className="inline-flex px-3 py-1.5 text-xs rounded-lg bg-slate-100 cursor-pointer">
              {uploading === 'maint' ? 'Uploading…' : 'Upload'}
              <input type="file" accept="image/*" className="hidden" onChange={(e) => { const f=e.target.files?.[0]; if(!f) return; void (async()=>{ setUploading('maint'); try { const up=await uploadAttachment(f,'branding'); setMaintenanceImageUrl(up.url); await updateBranding({ maintenanceImageUrl: up.url }); setLocalMsg('Maintenance image updated'); } catch(err){ setLocalMsg(err instanceof Error?err.message:'Upload failed'); } finally { setUploading(null); } })(); }} />
            </label>
            <input value={maintenanceImageUrl} onChange={(e)=>setMaintenanceImageUrl(e.target.value)} className="w-full px-2 py-1 text-xs border rounded font-mono" placeholder="Or paste URL" />
          </div>
          <div className="space-y-2">
            <label className="text-xs text-slate-500">404 image</label>
            {site404ImageUrl ? <img src={site404ImageUrl} alt="" className="h-28 object-contain rounded-lg border" /> : null}
            <label className="inline-flex px-3 py-1.5 text-xs rounded-lg bg-slate-100 cursor-pointer">
              {uploading === '404' ? 'Uploading…' : 'Upload'}
              <input type="file" accept="image/*" className="hidden" onChange={(e) => { const f=e.target.files?.[0]; if(!f) return; void (async()=>{ setUploading('404'); try { const up=await uploadAttachment(f,'branding'); setSite404ImageUrl(up.url); await updateBranding({ site404ImageUrl: up.url }); setLocalMsg('404 image updated'); } catch(err){ setLocalMsg(err instanceof Error?err.message:'Upload failed'); } finally { setUploading(null); } })(); }} />
            </label>
            <input value={site404ImageUrl} onChange={(e)=>setSite404ImageUrl(e.target.value)} className="w-full px-2 py-1 text-xs border rounded font-mono" placeholder="Or paste URL" />
          </div>
        </div>
        <button type="button" className="px-3 py-1.5 text-sm text-white bg-brand-600 rounded-lg" onClick={() => void updateBranding({ maintenanceImageUrl: maintenanceImageUrl.trim(), site404ImageUrl: site404ImageUrl.trim() }).then(()=>setLocalMsg('Mode images saved'))}>Save mode images</button>
      </div>
'''
        if '{/* Branding kit */}' in t:
            t = t.replace('{/* Branding kit */}', section + '\n      {/* Branding kit */}')
        elif 'Branding kit' in t:
            idx = t.find('Branding kit')
            start = t.rfind('<div', 0, idx)
            if start > 0:
                t = t[:start] + section + '\n      ' + t[start:]
        p.write_text(t)
        print('AdminFeaturesPage patched')
    else:
        print('AdminFeaturesPage already')

print('patch_mode_images_v1 done')
