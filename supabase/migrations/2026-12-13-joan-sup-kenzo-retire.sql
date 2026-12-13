-- 13/12/2026 : Joan entre dans le planning des superviseurs (coach en formation, 14h-0h heure française, OFF le dimanche)
-- et Kenzo (sub français) quitte le CRM : retiré de la liste des subs français et compte de connexion supprimé.
-- Son historique (feedbacks, suivis terminés, pénalités, cams) reste tel quel.

-- 1. Joan dans planning.sups (seulement si elle n'y est pas déjà)
update public.app_state
set data = jsonb_set(data, '{sups,sup-joan}', '{"name": "Joan", "color": "#fb923c", "focus": "", "alsoPf": "", "days": ["14h-0h", "14h-0h", "14h-0h", "14h-0h", "14h-0h", "14h-0h", "OFF"], "email": "zhodebrian@gmail.com", "order": 12}'::jsonb),
    version = version + 1, updated_by = 'claude-joan-kenzo', updated_at = now()
where key = 'planning' and not (data->'sups' ? 'sup-joan');

-- 2. Kenzo retiré des subs français
update public.app_state
set data = data #- '{frSups,fr-kenzo}', version = version + 1, updated_by = 'claude-joan-kenzo', updated_at = now()
where key = 'planning' and data->'frSups' ? 'fr-kenzo';

-- 3. Compte de connexion de Kenzo supprimé (plus d'accès au site)
delete from auth.users where email = 'kenzoboucher@gmail.com';
