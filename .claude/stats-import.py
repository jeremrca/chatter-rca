#!/usr/bin/env python3
"""Import des statistiques MyPulse jour par jour dans app_state (clé « stats »).

Usage :
  python3 -I .claude/stats-import.py manquants          -> jours à relever : la veille + les jours manquants des 7 derniers jours complets (heure de Paris)
  python3 -I .claude/stats-import.py importer FICHIER   -> contrôle puis écrit les jours du fichier

FICHIER : {"AAAA-MM-JJ": {"rows": [[chatter_id, nom, messages, offres_proposees, vendues, eur, usd], ...],
                          "check": {"eur": total_EUR_attribue, "usd": total_USD_attribue, "sold": total_ventes_attribuees}}}
Le jour n'est écrit que si les sommes des lignes correspondent à "check" (à 0,05 près) : sinon rien n'est écrit.
Seule la clé « stats » est modifiée (jamais une autre ligne de app_state).
"""
import json, subprocess, sys, secrets, re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

PROJET = 'cflxwuiekkoegubjbiow'
PARIS = ZoneInfo('Europe/Paris')


def requete(sql, lecture=True):
    cmd = ['supabase', 'db', 'query', f'--remote={PROJET}', '-o', 'json']
    cmd += ['--read-only'] if lecture else ['--yes']
    r = subprocess.run(cmd + [sql], capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        sys.exit(f'Erreur Supabase : {r.stderr.strip()[:500]}')
    return json.loads(r.stdout)


def jours_presents():
    d = requete("select coalesce(jsonb_agg(k), '[]') as j from public.app_state, jsonb_object_keys(data->'days') k where key='stats'")
    rows = d['rows'] if isinstance(d, dict) else d
    return set(rows[0]['j'] or []) if rows else set()


def manquants():
    hier = datetime.now(PARIS).date() - timedelta(days=1)
    voulus = [(hier - timedelta(days=i)).isoformat() for i in range(6, -1, -1)]
    deja = jours_presents()
    # la veille est toujours (re)relevée ; les autres jours seulement s'ils manquent
    print(json.dumps([d for d in voulus if d not in deja or d == hier.isoformat()]))


def importer(fichier):
    data = json.load(open(fichier))
    aujourd_hui = datetime.now(PARIS).date().isoformat()
    for jour, v in data.items():
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', jour) or jour >= aujourd_hui:
            sys.exit(f'{jour} : date refusée (seulement des jours terminés, heure de Paris)')
        rows, chk = v.get('rows'), v.get('check') or {}
        if not rows:
            sys.exit(f'{jour} : aucune ligne')
        propres, vus = [], set()
        for r in rows:
            if len(r) != 7:
                sys.exit(f'{jour} : ligne mal formée {r}')
            cid = int(r[0])
            if cid in vus:
                sys.exit(f'{jour} : chatteur {cid} en double')
            vus.add(cid)
            nom = str(r[1]) if r[1] not in (None, '', 'None') else f'#{cid}'
            n = [int(r[2]), int(r[3]), int(r[4])]
            m = [round(float(r[5]), 2), round(float(r[6]), 2)]
            if min(n + m) < 0:
                sys.exit(f'{jour} : valeur négative pour {cid}')
            propres.append([cid, nom] + n + m)
        sommes = {'eur': sum(r[5] for r in propres), 'usd': sum(r[6] for r in propres), 'sold': sum(r[4] for r in propres)}
        for k in ('eur', 'usd', 'sold'):
            if k not in chk:
                sys.exit(f'{jour} : contrôle « {k} » absent')
            if abs(sommes[k] - float(chk[k])) > 0.05:
                sys.exit(f'{jour} : écart sur {k} (lignes {sommes[k]:.2f} / MyPulse {float(chk[k]):.2f}) : rien écrit')
        data[jour] = {'rows': propres, 'src': 'mypulse get_team_sales net · tâche quotidienne'}
    for jour, v in sorted(data.items()):
        tag = 'j' + secrets.token_hex(6)
        val = json.dumps(v, ensure_ascii=False)
        if f'${tag}$' in val:
            sys.exit('valeur inattendue')
        sql = (f"update public.app_state set data = jsonb_set(coalesce(data, '{{\"days\":{{}}}}'::jsonb) || "
               f"case when data ? 'days' then '{{}}'::jsonb else '{{\"days\":{{}}}}'::jsonb end, "
               f"array['days', ${tag}${jour}${tag}$], ${tag}${val}${tag}$::jsonb), version = version + 1, "
               f"updated_by = 'tache-stats-quotidienne', updated_at = now() where key = 'stats'")
        requete(sql, lecture=False)
        print(f'{jour} : {len(v["rows"])} lignes écrites')
    print('Jours présents en base :', len(jours_presents()))


if __name__ == '__main__':
    if len(sys.argv) >= 2 and sys.argv[1] == 'manquants':
        manquants()
    elif len(sys.argv) == 3 and sys.argv[1] == 'importer':
        importer(sys.argv[2])
    else:
        sys.exit(__doc__)
