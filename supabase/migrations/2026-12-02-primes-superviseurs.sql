-- 2026-12-02 · Primes superviseurs — demande du propriétaire
-- L'onglet privé « Pénalités superviseurs » devient « Prime/pénalité superviseur » : on y saisit aussi des primes.
-- Avant : sup_penalites ne contient que des pénalités (pts = malus).
-- Après : nouvelle colonne kind = 'pen' (pénalité, malus) ou 'pri' (prime, bonus) ; pts reste toujours positif.
--         Les lignes existantes deviennent automatiquement des pénalités ('pen').
-- Droits inchangés : seuls les comptes de sup_penalites_acces lisent et écrivent.
-- Accès de Mika : ajouté par un second script, non commité (dépôt public, adresse e-mail) :
--   insert into public.sup_penalites_acces (email, nom) select email, 'Mika' from public.direction where … on conflict do nothing;
-- Idempotent : « if not exists », « drop … if exists ».

alter table public.sup_penalites add column if not exists kind text not null default 'pen';
alter table public.sup_penalites drop constraint if exists sup_penalites_kind_check;
alter table public.sup_penalites add constraint sup_penalites_kind_check check (kind in ('pen', 'pri'));
