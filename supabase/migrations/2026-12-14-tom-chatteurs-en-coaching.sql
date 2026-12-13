-- 14/12/2026 · Tom (manager) : accès à « 🔒 Chatteurs en coaching », à la demande du propriétaire.
-- La même liste (sup_penalites_acces) ouvre aussi « Décisions » et l'onglet des pénalités et primes des superviseurs.
insert into public.sup_penalites_acces (email, nom) values ('tompromanager@gmail.com', 'Tom') on conflict do nothing;
