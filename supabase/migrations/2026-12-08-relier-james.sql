-- 08/12/2026 : fiche du sub français James enregistrée dans le planning avec son e-mail de connexion
-- (e-mail masqué ici car le dépôt est public). Exécuté une fois, avec l'accord du propriétaire, après sauvegarde.
update public.app_state
set data = jsonb_set(data, '{frSups,fr-james}', '{"name":"James","order":3,"models":{},"email":"<e-mail de James>"}'::jsonb, true),
    version = version + 1, updated_by = 'claude'
where key = 'planning' and data->'frSups' is not null and not (data->'frSups' ? 'fr-james');
