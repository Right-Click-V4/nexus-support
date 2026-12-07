import { supabase, isSupabaseConfigured } from './supabase';

export const SITE404_FORM_NAME = '__nexus_site_404__';
const LOCAL_KEY = 'nexus-site-404-on';

export function readSite404Cache(): boolean {
  try {
    return localStorage.getItem(LOCAL_KEY) === '1';
  } catch {
    return false;
  }
}

export function writeSite404Cache(on: boolean) {
  try {
    localStorage.setItem(LOCAL_KEY, on ? '1' : '0');
  } catch {
    /* ignore */
  }
}

function parseOn(data: { description?: string | null; active?: boolean | null } | null): boolean {
  if (!data) return false;
  const d = String(data.description || '').toLowerCase().trim();
  if (d === 'on' || d === 'true' || d === '1') return true;
  if (d === 'off' || d === 'false' || d === '0') return false;
  return data.active === true;
}

export async function fetchSite404(): Promise<boolean> {
  if (!isSupabaseConfigured || !supabase) return readSite404Cache();
  try {
    const { data, error } = await supabase
      .from('forms')
      .select('description, active')
      .eq('name', SITE404_FORM_NAME)
      .maybeSingle();
    if (error) {
      const { data: d2 } = await supabase
        .from('forms')
        .select('description')
        .eq('name', SITE404_FORM_NAME)
        .maybeSingle();
      const on = String(d2?.description || '').toLowerCase() === 'on';
      writeSite404Cache(on);
      return on;
    }
    const on = parseOn(data);
    writeSite404Cache(on);
    return on;
  } catch {
    return readSite404Cache();
  }
}

export async function saveSite404(on: boolean): Promise<void> {
  writeSite404Cache(on);
  if (!isSupabaseConfigured || !supabase) return;
  const payload: Record<string, unknown> = {
    name: SITE404_FORM_NAME,
    description: on ? 'on' : 'off',
    active: on,
  };
  const { data, error } = await supabase
    .from('forms')
    .select('id')
    .eq('name', SITE404_FORM_NAME)
    .maybeSingle();
  if (error) throw error;
  if (data?.id) {
    const { error: upErr } = await supabase.from('forms').update(payload).eq('id', data.id);
    if (upErr) {
      const { error: up2 } = await supabase
        .from('forms')
        .update({ name: SITE404_FORM_NAME, description: on ? 'on' : 'off' })
        .eq('id', data.id);
      if (up2) throw up2;
    }
  } else {
    const { error: insErr } = await supabase.from('forms').insert({ ...payload, fields: [] });
    if (insErr) {
      const { error: ins2 } = await supabase
        .from('forms')
        .insert({ name: SITE404_FORM_NAME, description: on ? 'on' : 'off' });
      if (ins2) throw ins2;
    }
  }
}
