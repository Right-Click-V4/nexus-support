import { supabase, isSupabaseConfigured } from './supabase';

export const MAINTENANCE_FORM_NAME = '__nexus_maintenance__';
const LOCAL_KEY = 'nexus-maintenance-on';

export function readMaintenanceCache(): boolean {
  try {
    return localStorage.getItem(LOCAL_KEY) === '1';
  } catch {
    return false;
  }
}

export function writeMaintenanceCache(on: boolean) {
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

export async function fetchMaintenance(): Promise<boolean> {
  if (!isSupabaseConfigured || !supabase) return readMaintenanceCache();
  try {
    const { data, error } = await supabase
      .from('forms')
      .select('description, active')
      .eq('name', MAINTENANCE_FORM_NAME)
      .maybeSingle();
    if (error) {
      const { data: d2 } = await supabase
        .from('forms')
        .select('description')
        .eq('name', MAINTENANCE_FORM_NAME)
        .maybeSingle();
      const on = String(d2?.description || '').toLowerCase() === 'on';
      writeMaintenanceCache(on);
      return on;
    }
    const on = parseOn(data);
    writeMaintenanceCache(on);
    return on;
  } catch {
    return readMaintenanceCache();
  }
}

export async function saveMaintenance(on: boolean): Promise<void> {
  writeMaintenanceCache(on);
  if (!isSupabaseConfigured || !supabase) return;
  const payload: Record<string, unknown> = {
    name: MAINTENANCE_FORM_NAME,
    description: on ? 'on' : 'off',
    active: on,
  };
  const { data, error } = await supabase
    .from('forms')
    .select('id')
    .eq('name', MAINTENANCE_FORM_NAME)
    .maybeSingle();
  if (error) throw error;
  if (data?.id) {
    const { error: upErr } = await supabase.from('forms').update(payload).eq('id', data.id);
    if (upErr) {
      const { error: up2 } = await supabase
        .from('forms')
        .update({ name: MAINTENANCE_FORM_NAME, description: on ? 'on' : 'off' })
        .eq('id', data.id);
      if (up2) throw up2;
    }
  } else {
    const { error: insErr } = await supabase.from('forms').insert({ ...payload, fields: [] });
    if (insErr) {
      const { error: ins2 } = await supabase
        .from('forms')
        .insert({ name: MAINTENANCE_FORM_NAME, description: on ? 'on' : 'off' });
      if (ins2) throw ins2;
    }
  }
}
