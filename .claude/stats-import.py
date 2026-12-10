#!/usr/bin/env python3
"""Import des statistiques MyPulse jour par jour dans app_state (clé « stats »).

Usage :
  python3 -I .claude/stats-import.py manquants          -> jours à relever : la veille + les jours manquants des 7 derniers jours complets (heure de Paris)
  python3 -I .claude/stats-import.py importer FICHIER   -> contrôle puis écrit les jours du fichier
  python3 -I .claude/stats-import.py mypulse AAAA-MM-JJ REPONSE
      -> lit la réponse brute de get_team_sales(from=to=AAAA-MM-JJ, with_message_stats=true) enregistrée
         dans le fichier REPONSE, construit les lignes et le contrôle, puis écrit le jour (aucune recopie à la main)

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


def lire_reponse(chemin):
    t = open(chemin).read().strip()
    d = json.loads(t)
    if isinstance(d, list):            # enveloppe [{"type": "text", "text": "..."}]
        d = json.loads(''.join(x.get('text', '') for x in d))
    return d


def depuis_mypulse(jour, chemin):
    d = lire_reponse(chemin)
    if not str(d.get('from', '')).startswith(jour) or not str(d.get('to', '')).startswith(jour):
        sys.exit(f"La réponse couvre {d.get('from')} → {d.get('to')}, pas le seul jour {jour}")
    if 'message_stats' not in d:
        sys.exit('message_stats absent : relancer get_team_sales avec with_message_stats=true')
    L, cur = {}, {}

    def ligne(cid, nom):
        cid = int(cid)
        if cid not in L:
            L[cid] = [cid, nom, 0, 0, 0, 0.0, 0.0]
        elif nom and L[cid][1] in (None, ''):
            L[cid][1] = nom
        return L[cid]
    for m in d['message_stats'].get('chatters', []):
        r = ligne(m['chatter_id'], m.get('chatter'))
        r[2] += int(m.get('messages') or 0); r[3] += int(m.get('ppv_offered') or 0)
    check = {'eur': 0.0, 'usd': 0.0, 'sold': 0}
    non_attr_ppv = 0
    for c in d['by_currency']:
        k = {'EUR': 'eur', 'USD': 'usd'}.get(c['currency'])
        if not k:
            sys.exit(f"Devise inconnue {c['currency']}")
        i = 5 if k == 'eur' else 6
        for x in c.get('chatters', []):
            r = ligne(x['chatter_id'], x.get('chatter'))
            r[4] += int(x.get('ppv_sales') or 0); r[i] = round(r[i] + float(x.get('amount') or 0), 2)
        for x in c.get('stopped_selling', []):
            ligne(x['chatter_id'], x.get('chatter'))
        non_attr = sum(float(x.get('amount') or 0) for x in c.get('unattributed', []))
        non_attr_ppv += sum(int(x.get('ppv_sales') or 0) for x in c.get('unattributed', []))
        check[k] = round(float(c['total']['amount']) - non_attr, 2)
    check['sold'] = int(d['counts']['ppv_sales']) - non_attr_ppv
    f = f'/tmp/rca-stats-{jour}.json'
    json.dump({jour: {'rows': sorted(L.values()), 'check': check}}, open(f, 'w'), ensure_ascii=False)
    importer(f)


if __name__ == '__main__':
    if len(sys.argv) >= 2 and sys.argv[1] == 'manquants':
        manquants()
    elif len(sys.argv) == 4 and sys.argv[1] == 'mypulse':
        depuis_mypulse(sys.argv[2], sys.argv[3])
    elif len(sys.argv) == 3 and sys.argv[1] == 'importer':
        importer(sys.argv[2])
    else:
        sys.exit(__doc__)
