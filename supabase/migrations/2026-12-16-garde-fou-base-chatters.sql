-- 16/12/2026 : garde-fou de la Base chatters (planning.dayoff).
-- Le 15/12, un seul enregistrement a vidé la base (177 fiches → 8). Désormais, pour un compte qui n'est ni admin ni Direction,
-- un enregistrement qui retirerait plus de 10 fiches d'un coup est corrigé par la base : les fiches retirées sont remises
-- (les modifications des autres fiches sont gardées). Retirer un chatteur à la fois (« A quitté l'agence », stop) reste possible.
-- Seul ajout à la fonction existante : le bloc « Base chatters » (le reste est recopié tel quel).
create or replace function public.app_state_garde_parties() returns trigger
language plpgsql as $function$
declare
  retires int;
begin
  if new.key in ('planning', 'plancfg', 'coaching', 'suivi', 'cams') and jsonb_typeof(old.data) = 'object' and jsonb_typeof(new.data) = 'object' then
    new.data := coalesce((select jsonb_object_agg(k, v) from jsonb_each(old.data) as e(k, v) where not (new.data ? k)), '{}'::jsonb) || new.data;
  end if;
  if new.key = 'coaching' and jsonb_typeof(old.data) = 'object' and old.data ? 'fr'
     and not (public.is_admin() or public.is_direction()) then
    new.data := jsonb_set(new.data, '{fr}', old.data -> 'fr');
  end if;
  -- Congés des superviseurs : seulement les administrateurs et la Direction
  if new.key = 'planning' and jsonb_typeof(old.data) = 'object' and jsonb_typeof(new.data) = 'object'
     and not (public.is_admin() or public.is_direction()) then
    if old.data ? 'supConges' then
      new.data := jsonb_set(new.data, '{supConges}', old.data -> 'supConges');
    else
      new.data := new.data - 'supConges';
    end if;
  end if;
  -- Base chatters : plus de 10 fiches retirées d'un coup par un compte qui n'est ni admin ni Direction → remises
  if new.key = 'planning' and jsonb_typeof(old.data -> 'dayoff') = 'object'
     and not (public.is_admin() or public.is_direction()) then
    select count(*) into retires from jsonb_object_keys(old.data -> 'dayoff') as k
     where not (coalesce(new.data -> 'dayoff', '{}'::jsonb) ? k);
    if retires > 10 then
      new.data := jsonb_set(new.data, '{dayoff}', (old.data -> 'dayoff') || coalesce(new.data -> 'dayoff', '{}'::jsonb));
    end if;
  end if;
  return new;
end $function$;
-- Le déclencheur app_state_garde_parties existe déjà et appelle cette fonction : rien d'autre à changer.
