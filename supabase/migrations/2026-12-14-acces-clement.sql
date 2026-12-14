-- 14/12/2026 · Accès « clement » (associé) aux données du site, sans compte Supabase.
-- Lire, ajouter, modifier ; pas de suppression, pas de structure (tables), pas de sécurité (RLS).
-- Le mot de passe n'est pas noté ici : il est dans backups/acces-clement.txt (ignoré par git), transmis en privé.
-- Connexion : postgresql://clement.cflxwuiekkoegubjbiow:<mot de passe>@aws-0-ap-southeast-1.pooler.supabase.com:5432/postgres
do $$ begin
  if not exists (select 1 from pg_roles where rolname = 'clement') then
    create role clement login password '<mot de passe généré>' bypassrls;
  end if;
end $$;
grant usage on schema public to clement;
grant select, insert, update on all tables in schema public to clement;
grant usage, select on all sequences in schema public to clement;
grant execute on all functions in schema public to clement;
-- Couper l'accès : alter role clement nologin;
-- Changer le mot de passe : alter role clement password '<nouveau>';
-- Nouvelles tables créées plus tard : refaire le « grant select, insert, update on all tables » ci-dessus.
