-- 12/12/2026 · Tom (manager) : accès Direction + administrateur, à la demande du propriétaire
insert into public.direction (email) values ('tompromanager@gmail.com') on conflict do nothing;
insert into public.admins (email) values ('tompromanager@gmail.com') on conflict do nothing;
