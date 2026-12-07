import { supabase, isSupabaseConfigured } from './supabase';

export const BRANDING_FORM_NAME = '__nexus_branding__';
const LOCAL_KEY = 'nexus-branding-v1';

export type BrandingSettings = {
  logoUrl: string;
  faviconUrl: string;
  primaryColor: string;
  appName: string;
  maintenanceMessage: string;
  maintenanceImageUrl: string;
  site404ImageUrl: string;
};

export const DEFAULT_BRANDING: BrandingSettings = {
  logoUrl: '',
  faviconUrl: '',
  primaryColor: '#8b5cf6',
  appName: 'Nexus Ops',
  maintenanceMessage: "Nexus Ops is under maintenance. We'll be right back!",
  maintenanceImageUrl: '',
  site404ImageUrl: '',
};

function normalize(raw: Partial<BrandingSettings> | null | undefined): BrandingSettings {
  return {
    logoUrl: String(raw?.logoUrl || '').trim(),
    faviconUrl: String(raw?.faviconUrl || '').trim(),
    primaryColor: normalizeHex(raw?.primaryColor) || DEFAULT_BRANDING.primaryColor,
    appName: String(raw?.appName || DEFAULT_BRANDING.appName).trim() || DEFAULT_BRANDING.appName,
    maintenanceMessage:
      String(raw?.maintenanceMessage || DEFAULT_BRANDING.maintenanceMessage).trim() ||
      DEFAULT_BRANDING.maintenanceMessage,
    maintenanceImageUrl: String(raw?.maintenanceImageUrl || '').trim(),
    site404ImageUrl: String(raw?.site404ImageUrl || '').trim(),
  };
}

function normalizeHex(v?: string | null): string {
  if (!v) return '';
  let s = String(v).trim();
  if (!s.startsWith('#')) s = `#${s}`;
  if (/^#[0-9a-fA-F]{3}$/.test(s)) {
    s = `#${s[1]}${s[1]}${s[2]}${s[2]}${s[3]}${s[3]}`;
  }
  if (!/^#[0-9a-fA-F]{6}$/.test(s)) return '';
  return s.toLowerCase();
}

export function readBrandingCache(): BrandingSettings {
  try {
    const raw = localStorage.getItem(LOCAL_KEY);
    if (!raw) return { ...DEFAULT_BRANDING };
    return normalize(JSON.parse(raw));
  } catch {
    return { ...DEFAULT_BRANDING };
  }
}

export function writeBrandingCache(b: BrandingSettings) {
  try {
    localStorage.setItem(LOCAL_KEY, JSON.stringify(b));
  } catch {
    /* ignore */
  }
}

export async function fetchBranding(): Promise<BrandingSettings> {
  if (!isSupabaseConfigured || !supabase) return readBrandingCache();
  const { data, error } = await supabase
    .from('forms')
    .select('description')
    .eq('name', BRANDING_FORM_NAME)
    .maybeSingle();
  if (error || !data?.description) return readBrandingCache();
  try {
    const parsed = normalize(JSON.parse(String(data.description)));
    writeBrandingCache(parsed);
    return parsed;
  } catch {
    return readBrandingCache();
  }
}

export async function saveBranding(partial: Partial<BrandingSettings>): Promise<BrandingSettings> {
  const next = normalize({ ...readBrandingCache(), ...partial });
  writeBrandingCache(next);
  if (!isSupabaseConfigured || !supabase) return next;
  const payload = {
    name: BRANDING_FORM_NAME,
    description: JSON.stringify(next),
    active: true,
  };
  const { data, error } = await supabase
    .from('forms')
    .select('id')
    .eq('name', BRANDING_FORM_NAME)
    .maybeSingle();
  if (error) throw error;
  if (data?.id) {
    const { error: upErr } = await supabase.from('forms').update(payload).eq('id', data.id);
    if (upErr) throw upErr;
  } else {
    const { error: insErr } = await supabase.from('forms').insert({ ...payload, fields: [] });
    if (insErr) throw insErr;
  }
  return next;
}

export function applyBrandingToDom(b: BrandingSettings) {
  const root = document.documentElement;
  const c500 = b.primaryColor || DEFAULT_BRANDING.primaryColor;
  const c400 = c500;
  const c600 = c500;
  const c700 = c500;
  const c800 = c500;
  let style = document.getElementById('nexus-branding-vars') as HTMLStyleElement | null;
  if (!style) {
    style = document.createElement('style');
    style.id = 'nexus-branding-vars';
    document.head.appendChild(style);
  }
  style.textContent = `
    :root {
      --brand-500: ${c500};
      --brand-600: ${c600};
    }
    .bg-brand-400, .hover\\:bg-brand-400:hover { background-color: ${c400} !important; }
    .bg-brand-500, .hover\\:bg-brand-500:hover { background-color: ${c500} !important; }
    .bg-brand-600, .hover\\:bg-brand-600:hover, .hover\\:bg-brand-700:hover { background-color: ${c600} !important; }
    .bg-brand-700 { background-color: ${c700} !important; }
    .text-brand-500, .text-brand-600 { color: ${c600} !important; }
    .border-brand-500, .border-brand-600 { border-color: ${c600} !important; }
  `;
  const fav = b.faviconUrl.trim();
  let link = document.querySelector<HTMLLinkElement>('link[data-nexus-favicon="1"]');
  if (!link) {
    link = document.createElement('link');
    link.rel = 'icon';
    link.setAttribute('data-nexus-favicon', '1');
    document.head.appendChild(link);
  }
  if (fav) {
    link.href = fav;
  } else {
    const base = (import.meta as { env?: { BASE_URL?: string } }).env?.BASE_URL || '/';
    link.href = `${base}favicon.svg`;
  }
  if (b.appName) {
    document.title = b.appName;
  }
}
