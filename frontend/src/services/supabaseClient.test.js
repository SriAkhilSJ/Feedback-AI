import { afterEach, describe, expect, it, vi } from 'vitest';

describe('the Supabase client fallback', () => {
  afterEach(() => {
    vi.unstubAllEnvs();
    vi.resetModules();
  });

  it('answers every call with a refusal rather than throwing when no keys are configured', async () => {
    vi.resetModules();
    vi.stubEnv('VITE_SUPABASE_URL', '');
    vi.stubEnv('VITE_SUPABASE_ANON_KEY', '');
    const mod = await import('../services/supabaseClient');

    const session = await mod.supabase.auth.getSession();
    expect(session.data.session).toBeNull();

    const signIn = await mod.supabase.auth.signInWithPassword({ email: 'a@b.c', password: 'x' });
    expect(signIn.error.message).toMatch(/not configured/i);

    const signUp = await mod.supabase.auth.signUp({ email: 'a@b.c', password: 'x' });
    expect(signUp.error.message).toMatch(/not configured/i);

    const sub = mod.supabase.auth.onAuthStateChange(() => {});
    expect(typeof sub.data.subscription.unsubscribe).toBe('function');
    sub.data.subscription.unsubscribe();

    await expect(mod.supabase.auth.signOut()).resolves.toEqual({ error: null });
    await expect(mod.supabase.auth.resetPasswordForEmail('a@b.c')).resolves.toEqual({ error: null });

    const row = await mod.supabase.from('workspaces').select('*').eq('id', 'x').single();
    expect(row).toEqual({ data: null, error: null });
  });

  it('treats the placeholder key as not configured', async () => {
    vi.resetModules();
    vi.stubEnv('VITE_SUPABASE_URL', 'https://your-project.supabase.co');
    vi.stubEnv('VITE_SUPABASE_ANON_KEY', 'your-supabase-key');
    const { isSupabaseConfigured } = await import('../services/supabaseClient');
    expect(isSupabaseConfigured).toBe(false);
  });
});
