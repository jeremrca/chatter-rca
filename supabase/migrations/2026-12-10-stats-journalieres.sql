-- 10/12/2026 · Classement et progression du coaching : statistiques MyPulse jour par jour
-- Nouvelle ligne partagée « stats » (lue par toute l'équipe, écrite seulement par les administrateurs).
-- Script idempotent. À exécuter seulement après accord du propriétaire et sauvegarde de app_state.

insert into public.app_state (key, data) values ('stats', '{"days": {}}'::jsonb) on conflict (key) do nothing;

-- « stats » rejoint les clés réservées aux administrateurs (resserre les droits, n'en ajoute aucun)
drop policy if exists "equipe modification" on public.app_state;
create policy "equipe modification" on public.app_state for update to authenticated
  using ((key <> all (array['settings', 'asvcfg', 'plancfg', 'stats'])) or public.is_admin())
  with check ((key <> all (array['settings', 'asvcfg', 'plancfg', 'stats'])) or public.is_admin());
