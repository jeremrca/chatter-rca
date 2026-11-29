-- 2026-11-30 · Pénalités superviseurs — demande du propriétaire
-- Visibles uniquement par le propriétaire, Clément et Billy (pas par le reste de la Direction ni par les superviseurs).
-- Avant : rien.
-- Après : deux nouvelles tables, séparées du reste du site (app_state n'est pas touchée).
--   sup_penalites_acces : les comptes autorisés (une ligne par personne). Ne se modifie qu'en SQL.
--   sup_penalites       : les pénalités (superviseur, date, points, motif, qui l'a ajoutée).
-- Droits : un compte ne lit, n'ajoute, ne modifie ou ne supprime une pénalité superviseur que s'il figure dans
--          sup_penalites_acces. Personne d'autre ne peut les lire, même hors du site.
-- Les adresses e-mail autorisées sont ajoutées par un second script, non commité (dépôt public) :
--   insert into public.sup_penalites_acces (email, nom) values ('<e-mail>', 'Jérémy'), … on conflict do nothing;
-- Idempotent : « if not exists », « create or replace », « drop … if exists ».

create table if not exists public.sup_penalites_acces (
  email text primary key,
  nom   text                                   -- prénom affiché (« ajoutée par Clément »)
);
alter table public.sup_penalites_acces enable row level security;
drop policy if exists "sup penalites acces lecture soi" on public.sup_penalites_acces;
create policy "sup penalites acces lecture soi" on public.sup_penalites_acces
  for select to authenticated using (lower(email) = lower(auth.jwt() ->> 'email'));

create table if not exists public.sup_penalites (
  id         uuid primary key default gen_random_uuid(),
  wk         date not null,                    -- lundi de la semaine
  date       date not null,
  sup_id     text,
  sup_name   text not null,
  pts        numeric not null default 0,
  motif      text,
  created_by text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index if not exists sup_penalites_wk on public.sup_penalites (wk);
alter table public.sup_penalites enable row level security;
drop policy if exists "sup penalites acces" on public.sup_penalites;
create policy "sup penalites acces" on public.sup_penalites
  for all to authenticated
  using (exists (select 1 from public.sup_penalites_acces a where lower(a.email) = lower(auth.jwt() ->> 'email')))
  with check (exists (select 1 from public.sup_penalites_acces a where lower(a.email) = lower(auth.jwt() ->> 'email')));

-- Qui l'a ajoutée (prénom de la liste d'accès), rempli par la base et pas par le site
create or replace function public.sup_penalites_signe()
returns trigger
language plpgsql
security definer
set search_path = public
as $function$
begin
  if tg_op = 'INSERT' then
    new.created_by := coalesce((select a.nom from public.sup_penalites_acces a where lower(a.email) = lower(auth.jwt() ->> 'email')), new.created_by);
    new.created_at := now();
  else
    new.created_by := old.created_by;
    new.created_at := old.created_at;
  end if;
  new.updated_at := now();
  return new;
end $function$;
drop trigger if exists sup_penalites_signe on public.sup_penalites;
create trigger sup_penalites_signe before insert or update on public.sup_penalites
  for each row execute function public.sup_penalites_signe();

grant select on public.sup_penalites_acces to authenticated;
grant select, insert, update, delete on public.sup_penalites to authenticated;
