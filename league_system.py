"""
DONNA FC: Underground Manager - League System
4 serie (A/B/C/D) con promozioni/retrocessioni + Coppa Nazionale
"""

import random
import os
import json
from typing import Dict, List, Optional

# ─────────────────────────────────────────────────────────────
# SUFFISSI PER NOMI SQUADRA
# ─────────────────────────────────────────────────────────────
TEAM_SUFFIXES = [
    'FC', 'Calcio Femminile', 'Women', 'Ladies FC',
    'Femminile', 'CF', 'ASD', 'United Women', 'Women FC',
]

def load_cities() -> List[str]:
    base = os.path.dirname(os.path.abspath(__file__))
    try:
        path = os.path.join(base, 'Squadre.txt')
        return [l.strip() for l in open(path, encoding='utf-8').read().splitlines() if l.strip()]
    except Exception:
        return ['Roma','Milano','Napoli','Torino','Firenze','Bologna','Venezia',
                'Genova','Palermo','Bari','Catania','Verona','Trieste','Padova']

def make_team_name(city: str) -> str:
    suffix = random.choice(TEAM_SUFFIXES)
    return f"{city} {suffix}"

def generate_all_team_names(player_team_name: str) -> Dict[str, List[Dict]]:
    """
    Genera 40 squadre divise in 4 serie da 10.
    Ogni citta usata una sola volta, suffisso diverso per ciascuna.
    """
    cities = load_cities()
    random.shuffle(cities)
    # Prendi le prime 40 citta (ne abbiamo 122, ampio margine)
    cities = cities[:40]

    series_quality = {
        'A': ['elite', 'elite', 'good', 'good', 'good', 'good', 'average', 'average', 'average', 'average'],
        'B': ['good', 'good', 'average', 'average', 'average', 'average', 'weak', 'weak', 'weak', 'weak'],
        'C': ['average', 'average', 'weak', 'weak', 'weak', 'weak', 'poor', 'poor', 'poor', 'poor'],
        'D': ['weak', 'weak', 'poor', 'poor', 'poor', 'poor', 'poor', 'poor', 'poor', 'poor'],
    }

    # Ogni citta riceve un suffisso diverso, in ordine ciclico
    suffixes_cycle = TEAM_SUFFIXES.copy()
    random.shuffle(suffixes_cycle)

    result = {}
    city_idx = 0

    for serie in ['A', 'B', 'C', 'D']:
        teams = []
        for i, quality in enumerate(series_quality[serie]):
            city = cities[city_idx] if city_idx < len(cities) else f"Citta {city_idx+1}"
            suffix = suffixes_cycle[city_idx % len(suffixes_cycle)]
            name = f"{city} {suffix}"
            teams.append({'name': name, 'city': city, 'quality': quality})
            city_idx += 1
        result[serie] = teams

    # Inserisci la squadra del giocatore in Serie A pos 0 se non gia presente
    all_names = [t['name'] for s in result.values() for t in s]
    if player_team_name not in all_names:
        result['A'][0]['name'] = player_team_name
        result['A'][0]['quality'] = 'good'

    return result


# ─────────────────────────────────────────────────────────────
# LEAGUE MANAGER
# ─────────────────────────────────────────────────────────────

class LeagueManager:
    """
    Gestisce le 4 serie, promozioni/retrocessioni e la Coppa Nazionale.
    Si appoggia al DatabaseManager esistente.
    """

    PROMOTIONS_PER_SERIE = 3   # prime 3 salgono
    RELEGATIONS_PER_SERIE = 3  # ultime 3 scendono
    TEAMS_PER_SERIE = 10

    def __init__(self, db):
        self.db = db

    # ── Leggi serie squadra ──────────────────────────────────
    def get_team_serie(self, team_id: int) -> str:
        conn = self.db.connect()
        cur = conn.cursor()
        cur.execute("SELECT serie FROM teams WHERE id = ?", (team_id,))
        row = cur.fetchone()
        conn.close()
        return row['serie'] if row else 'A'

    def get_serie_teams(self, serie: str) -> List[Dict]:
        conn = self.db.connect()
        cur = conn.cursor()
        cur.execute("SELECT * FROM teams WHERE serie = ? ORDER BY name", (serie,))
        teams = [dict(r) for r in cur.fetchall()]
        conn.close()
        return teams

    def get_serie_standings(self, serie: str, season: int) -> List[Dict]:
        """Classifica per una singola serie"""
        teams = self.get_serie_teams(serie)
        team_ids = [t['id'] for t in teams]

        conn = self.db.connect()
        cur = conn.cursor()

        standings = []
        for t in teams:
            tid = t['id']
            cur.execute("""
                SELECT
                    COUNT(CASE WHEN played=1 THEN 1 END) as played,
                    COUNT(CASE WHEN played=1 AND (
                        (home_team_id=? AND home_score>away_score) OR
                        (away_team_id=? AND away_score>home_score)) THEN 1 END) as wins,
                    COUNT(CASE WHEN played=1 AND home_score=away_score THEN 1 END) as draws,
                    COUNT(CASE WHEN played=1 AND (
                        (home_team_id=? AND home_score<away_score) OR
                        (away_team_id=? AND away_score<home_score)) THEN 1 END) as losses,
                    SUM(CASE WHEN home_team_id=? THEN home_score WHEN away_team_id=? THEN away_score ELSE 0 END) as gf,
                    SUM(CASE WHEN home_team_id=? THEN away_score WHEN away_team_id=? THEN home_score ELSE 0 END) as ga
                FROM matches
                WHERE season=? AND competition='league'
                  AND (home_team_id=? OR away_team_id=?)
            """, (tid,tid,tid,tid,tid,tid,tid,tid, season, tid,tid))
            row = dict(cur.fetchone())
            gf = row['gf'] or 0
            ga = row['ga'] or 0
            standings.append({
                'id': t['id'], 'name': t['name'], 'serie': serie,
                'is_player_team': bool(t['is_player_team']),
                'played': row['played'] or 0,
                'wins': row['wins'] or 0,
                'draws': row['draws'] or 0,
                'losses': row['losses'] or 0,
                'goals_for': gf, 'goals_against': ga,
                'goal_diff': gf - ga,
                'points': (row['wins'] or 0) * 3 + (row['draws'] or 0)
            })

        conn.close()
        standings.sort(key=lambda x: (x['points'], x['goal_diff'], x['goals_for']), reverse=True)
        return standings

    def get_all_standings(self, season: int) -> Dict[str, List[Dict]]:
        """Classifiche di tutte le serie"""
        return {s: self.get_serie_standings(s, season) for s in ['A','B','C','D']}

    # ── Fine stagione: promozioni/retrocessioni ──────────────
    def process_season_end(self, season: int) -> Dict:
        """
        Elabora fine stagione:
        - Top 3 di B/C/D -> serie superiore
        - Ultimi 3 di A/B/C -> serie inferiore
        Restituisce report con movimenti
        """
        report = {'promoted': [], 'relegated': [], 'season': season}
        conn = self.db.connect()
        cur = conn.cursor()

        series_order = ['A', 'B', 'C', 'D']

        for i, serie in enumerate(series_order):
            standings = self.get_serie_standings(serie, season)

            # Retrocesse (ultime 3) - solo se non e Serie D
            if serie != 'D':
                relegated = standings[-self.RELEGATIONS_PER_SERIE:]
                next_serie = series_order[i + 1]
                for t in relegated:
                    cur.execute("UPDATE teams SET serie = ? WHERE id = ?", (next_serie, t['id']))
                    report['relegated'].append({
                        'team': t['name'], 'from': serie, 'to': next_serie,
                        'position': standings.index(t) + 1, 'points': t['points']
                    })

            # Promosse (prime 3) - solo se non e Serie A
            if serie != 'A':
                promoted = standings[:self.PROMOTIONS_PER_SERIE]
                prev_serie = series_order[i - 1]
                for t in promoted:
                    cur.execute("UPDATE teams SET serie = ? WHERE id = ?", (prev_serie, t['id']))
                    report['promoted'].append({
                        'team': t['name'], 'from': serie, 'to': prev_serie,
                        'position': standings.index(t) + 1, 'points': t['points']
                    })

        conn.commit()
        conn.close()

        # Aggiorna qualita squadre in base alla nuova serie
        self._update_team_quality_after_promotion(report)

        return report

    def _update_team_quality_after_promotion(self, report: Dict):
        """Aggiusta leggermente budget/reputazione dopo promozione/retrocessione"""
        conn = self.db.connect()
        cur = conn.cursor()
        for t in report['promoted']:
            # Bonus budget promozione
            cur.execute("UPDATE teams SET budget = budget + 500000, reputation = MIN(100, reputation+5) WHERE name = ?", (t['team'],))
        for t in report['relegated']:
            # Penalita retrocessione
            cur.execute("UPDATE teams SET budget = MAX(100000, budget - 200000), reputation = MAX(10, reputation-3) WHERE name = ?", (t['team'],))
        conn.commit()
        conn.close()

    # ── Genera calendario serie ──────────────────────────────
    def generate_serie_fixtures(self, serie: str, season: int) -> int:
        """Genera calendario campionato per una serie (andata+ritorno) - algoritmo circle method corretto"""
        teams = self.get_serie_teams(serie)
        team_ids = [t['id'] for t in teams]
        n = len(team_ids)

        if n % 2 == 1:
            team_ids.append(None)  # bye
            n += 1

        half = n // 2
        rounds = n - 1
        # Circle method corretto: fissa l'elemento 0, ruota gli altri n-1
        # Ref: https://en.wikipedia.org/wiki/Round-robin_tournament#Circle_method
        fixed    = team_ids[0]
        rotating = team_ids[1:]  # n-1 elementi da ruotare

        schedule_andata = []
        for r in range(rounds):
            pairs = []
            rot = rotating[r:] + rotating[:r]  # rotazione circolare
            # Prima coppia: fixed vs ultimo del circle
            h, a = fixed, rot[-1]
            if h is not None and a is not None:
                pairs.append((h, a))
            # Coppie rimanenti: rot[i] vs rot[n-2-i]
            for i in range(half - 1):
                h, a = rot[i], rot[n - 2 - i]
                if h is not None and a is not None and h != a:
                    pairs.append((h, a))
            schedule_andata.append(pairs)

        # Ritorno: inverti home/away
        schedule_ritorno = [[(a, h) for h, a in rnd] for rnd in schedule_andata]
        all_rounds = schedule_andata + schedule_ritorno

        conn = self.db.connect()
        cur = conn.cursor()
        for round_num, pairs in enumerate(all_rounds, 1):
            for home_id, away_id in pairs:
                cur.execute("""
                    INSERT INTO matches (season, round, home_team_id, away_team_id, competition, serie)
                    VALUES (?, ?, ?, ?, 'league', ?)
                """, (season, round_num, home_id, away_id, serie))
        conn.commit()
        conn.close()
        return len(all_rounds)

    def generate_all_leagues(self, season: int) -> Dict[str, int]:
        """Genera calendari per tutte le 4 serie"""
        return {s: self.generate_serie_fixtures(s, season) for s in ['A','B','C','D']}


# ─────────────────────────────────────────────────────────────
# COPPA NAZIONALE
# ─────────────────────────────────────────────────────────────

# Numeri di round per la coppa (lontani dal campionato che usa 1-18)
# Ogni turno ha ANDATA (round base) e RITORNO (round base + 1)
COPPA_ROUNDS = {
    'Primo Turno':    (100, 101),   # 32 → 16 squadre
    'Ottavi':         (110, 111),   # 16 → 8
    'Quarti':         (120, 121),   #  8 → 4
    'Semifinali':     (130, 131),   #  4 → 2
    'Finale':         (140, 141),   #  2 → 1 vincitrice
}
# Mappa round_num → nome turno + tipo (andata/ritorno)
_ROUND_TO_STAGE = {}
for _stage, (_andata, _ritorno) in COPPA_ROUNDS.items():
    _ROUND_TO_STAGE[_andata] = (_stage, 'andata')
    _ROUND_TO_STAGE[_ritorno] = (_stage, 'ritorno')


class CoppaManager:
    """
    Coppa Nazionale – eliminazione diretta con andata e ritorno.

    Partecipanti: 32 squadre (tutte tranne le ultime 8 di Serie D).

    Regola del gol in trasferta:
      - Si sommano i gol delle due partite (andata + ritorno).
      - In caso di parità nel totale, i gol segnati in trasferta
        contano DOPPIO. Se anche così è parità → rigori.

    Esempio:
      Andata:  Roma FC (casa) 2-1 Milano CF  → gol trasferta Milano: 1
      Ritorno: Milano CF (casa) 1-0 Roma FC  → gol trasferta Roma:   0
      Totale:  Roma 2, Milano 2  → pareggio!
      Gol in trasferta: Roma 0, Milano 1  → passa MILANO.

    Il formato prevede 5 turni:
      Primo Turno  (32→16), Ottavi (16→8), Quarti (8→4),
      Semifinali (4→2), Finale (2→1).
    """

    def __init__(self, db):
        self.db = db

    # ──────────────────────────────────────────────────────────
    # SETUP: seleziona le 32 squadre e genera il Primo Turno
    # ──────────────────────────────────────────────────────────
    def setup_coppa(self, season: int) -> Dict:
        """
        1. Prende tutte le 40 squadre.
        2. Ordina la Serie D per classifica e ESCLUDE le ultime 8.
        3. Sorteggia le 32 rimanenti e crea i 16 abbinamenti del Primo Turno.
        4. Inserisce le partite di ANDATA (round 100) nel database.
        """
        conn = self.db.connect()
        cur  = conn.cursor()

        # Recupera tutte le squadre
        cur.execute("SELECT id, name, serie FROM teams ORDER BY serie, name")
        all_teams = [dict(r) for r in cur.fetchall()]
        conn.close()

        # ── Calcola classifica Serie D per escludere le ultime 8 ──
        from_lm   = LeagueManager(self.db)
        serie_d_standings = from_lm.get_serie_standings('D', season)
        # IDs delle ultime 8 di Serie D (posizioni 3-10 dopo il sort)
        excluded_ids = {t['id'] for t in serie_d_standings[2:]}  # prime 2 restano, ultime 8 fuori

        # Le 32 partecipanti
        participants = [t for t in all_teams if t['id'] not in excluded_ids]

        if len(participants) < 32:
            # Fallback: includi comunque le prime 32 per sicurezza
            participants = all_teams[:32]

        # Mescola e accoppia: 1 vs 2, 3 vs 4, ...
        random.shuffle(participants)
        participants = participants[:32]

        # Salva le squadre partecipanti (reset coppa_group usato come flag)
        conn = self.db.connect()
        cur  = conn.cursor()
        cur.execute("UPDATE teams SET coppa_group = NULL")
        for t in participants:
            cur.execute("UPDATE teams SET coppa_group = 'IN' WHERE id = ?", (t['id'],))

        andata_round = COPPA_ROUNDS['Primo Turno'][0]  # 100
        ritorno_round= COPPA_ROUNDS['Primo Turno'][1]  # 101

        pairs = []
        for i in range(0, 32, 2):
            home = participants[i]['id']
            away = participants[i + 1]['id']
            pairs.append((home, away))
            # ANDATA: home gioca in casa
            cur.execute("""
                INSERT INTO matches
                  (season, round, home_team_id, away_team_id, competition, coppa_leg)
                VALUES (?, ?, ?, ?, 'coppa_ko', 'andata')
            """, (season, andata_round, home, away))
            # RITORNO: ruoli invertiti (away gioca in casa)
            cur.execute("""
                INSERT INTO matches
                  (season, round, home_team_id, away_team_id, competition, coppa_leg)
                VALUES (?, ?, ?, ?, 'coppa_ko', 'ritorno')
            """, (season, ritorno_round, away, home))

        conn.commit()
        conn.close()

        return {
            'participants': [t['name'] for t in participants],
            'excluded':     [t['name'] for t in all_teams if t['id'] in excluded_ids],
            'stage':        'Primo Turno',
            'pairs':        len(pairs)
        }

    # ──────────────────────────────────────────────────────────
    # REGOLA GOL IN TRASFERTA + RIGORI
    # ──────────────────────────────────────────────────────────
    @staticmethod
    def decide_tie(andata: Dict, ritorno: Dict) -> int:
        """
        Calcola chi passa tra team_A (casa nell'andata) e team_B (casa nel ritorno).

        andata  = {'home_id': X, 'away_id': Y, 'home_score': n, 'away_score': m}
        ritorno = {'home_id': Y, 'away_id': X, 'home_score': p, 'away_score': q}

        Restituisce l'id del vincitore.

        Logica:
          - team_A segna: andata.home_score + ritorno.away_score
          - team_B segna: andata.away_score + ritorno.home_score
          - Se parità totale → gol in trasferta (valgono doppio)
            * team_A gol trasferta = ritorno.away_score (ha giocato fuori nel ritorno)
            * team_B gol trasferta = andata.away_score  (ha giocato fuori nell'andata)
          - Se ancora parità → rigori simulati (50/50)
        """
        team_a = andata['home_id']
        team_b = andata['away_id']

        gol_a = andata['home_score'] + ritorno['away_score']
        gol_b = andata['away_score'] + ritorno['home_score']

        if gol_a > gol_b:
            return team_a
        if gol_b > gol_a:
            return team_b

        # Parità nel totale → gol in trasferta (doppi)
        trasferta_a = ritorno['away_score']   # A ha giocato fuori nel ritorno
        trasferta_b = andata['away_score']    # B ha giocato fuori nell'andata

        if trasferta_a > trasferta_b:
            return team_a
        if trasferta_b > trasferta_a:
            return team_b

        # Ancora parità → rigori (50/50)
        return random.choice([team_a, team_b])

    @staticmethod
    def simulate_penalties() -> tuple:
        """
        Simula una sequenza di rigori (5 tiri a testa).
        Restituisce (gol_a, gol_b) — solo per visualizzazione.
        """
        gol_a = sum(1 for _ in range(5) if random.random() < 0.75)
        gol_b = sum(1 for _ in range(5) if random.random() < 0.75)
        # Evita parità nei rigori (ripeti fino a differenza)
        while gol_a == gol_b:
            gol_a += (1 if random.random() < 0.5 else 0)
            gol_b += (1 if random.random() < 0.5 else 0)
        return gol_a, gol_b

    # ──────────────────────────────────────────────────────────
    # AVANZA AL TURNO SUCCESSIVO
    # ──────────────────────────────────────────────────────────
    def advance_coppa_ko(self, season: int) -> Optional[Dict]:
        """
        Controlla se l'andata E il ritorno del turno corrente sono stati
        entrambi giocati. Se sì, calcola i vincitori e genera il turno successivo.

        Restituisce un dict con info sul nuovo turno, o None se non c'è nulla da fare.
        """
        stages_sequence = [
            ('Primo Turno', 'Ottavi'),
            ('Ottavi',      'Quarti'),
            ('Quarti',      'Semifinali'),
            ('Semifinali',  'Finale'),
        ]

        conn = self.db.connect()
        cur  = conn.cursor()

        for current_stage, next_stage in stages_sequence:
            andata_r, ritorno_r   = COPPA_ROUNDS[current_stage]
            next_andata, next_rit = COPPA_ROUNDS[next_stage]

            # Controlla se andata e ritorno sono entrambi completati
            cur.execute("""
                SELECT
                  (SELECT COUNT(*) FROM matches
                   WHERE season=? AND competition='coppa_ko' AND round=?) as tot_a,
                  (SELECT SUM(played) FROM matches
                   WHERE season=? AND competition='coppa_ko' AND round=?) as done_a,
                  (SELECT COUNT(*) FROM matches
                   WHERE season=? AND competition='coppa_ko' AND round=?) as tot_r,
                  (SELECT SUM(played) FROM matches
                   WHERE season=? AND competition='coppa_ko' AND round=?) as done_r
            """, (season, andata_r, season, andata_r,
                  season, ritorno_r, season, ritorno_r))
            row = dict(cur.fetchone())

            tot_a  = row['tot_a']  or 0
            done_a = row['done_a'] or 0
            tot_r  = row['tot_r']  or 0
            done_r = row['done_r'] or 0

            # Il turno esiste ed è completo
            if tot_a > 0 and done_a == tot_a and tot_r > 0 and done_r == tot_r:

                # Verifica che il prossimo turno non sia già stato creato
                cur.execute("""
                    SELECT COUNT(*) as c FROM matches
                    WHERE season=? AND competition='coppa_ko' AND round=?
                """, (season, next_andata))
                if dict(cur.fetchone())['c'] > 0:
                    continue  # già creato, passa al turno successivo

                # Recupera le partite di andata del turno corrente
                cur.execute("""
                    SELECT m.id, m.home_team_id, m.away_team_id,
                           m.home_score, m.away_score,
                           ht.name as home_name, at.name as away_name
                    FROM matches m
                    JOIN teams ht ON m.home_team_id = ht.id
                    JOIN teams at ON m.away_team_id = at.id
                    WHERE m.season=? AND m.competition='coppa_ko' AND m.round=?
                    ORDER BY m.id
                """, (season, andata_r))
                andate = [dict(r) for r in cur.fetchall()]

                winners   = []
                summaries = []

                for a_match in andate:
                    # Trova la partita di ritorno corrispondente
                    cur.execute("""
                        SELECT id, home_team_id, away_team_id, home_score, away_score
                        FROM matches
                        WHERE season=? AND competition='coppa_ko' AND round=?
                          AND home_team_id=? AND away_team_id=?
                    """, (season, ritorno_r, a_match['away_team_id'], a_match['home_team_id']))
                    r_match = cur.fetchone()

                    if not r_match:
                        # Fallback: cerca invertita
                        cur.execute("""
                            SELECT id, home_team_id, away_team_id, home_score, away_score
                            FROM matches
                            WHERE season=? AND competition='coppa_ko' AND round=?
                              AND (home_team_id=? OR away_team_id=?)
                              AND id != ?
                        """, (season, ritorno_r,
                              a_match['home_team_id'], a_match['home_team_id'],
                              a_match['id']))
                        r_match = cur.fetchone()

                    if not r_match:
                        continue

                    r_match = dict(r_match)

                    andata_data = {
                        'home_id':    a_match['home_team_id'],
                        'away_id':    a_match['away_team_id'],
                        'home_score': a_match['home_score'] or 0,
                        'away_score': a_match['away_score'] or 0,
                    }
                    ritorno_data = {
                        'home_id':    r_match['home_team_id'],
                        'away_id':    r_match['away_team_id'],
                        'home_score': r_match['home_score'] or 0,
                        'away_score': r_match['away_score'] or 0,
                    }

                    winner_id = self.decide_tie(andata_data, ritorno_data)
                    winners.append(winner_id)

                    # Costruisce il sommario per le news
                    gol_a = andata_data['home_score'] + ritorno_data['away_score']
                    gol_b = andata_data['away_score'] + ritorno_data['home_score']
                    traf_a= ritorno_data['away_score']
                    traf_b= andata_data['away_score']
                    rigori= (gol_a == gol_b and traf_a == traf_b)
                    pen_a, pen_b = (self.simulate_penalties() if rigori else (0, 0))

                    winner_name = a_match['home_name'] if winner_id == a_match['home_team_id'] else a_match['away_name']
                    summaries.append({
                        'home':          a_match['home_name'],
                        'away':          a_match['away_name'],
                        'andata':        f"{andata_data['home_score']}-{andata_data['away_score']}",
                        'ritorno':       f"{ritorno_data['home_score']}-{ritorno_data['away_score']}",
                        'totale_home':   gol_a,
                        'totale_away':   gol_b,
                        'traf_home':     traf_a,
                        'traf_away':     traf_b,
                        'rigori':        rigori,
                        'pen_home':      pen_a if winner_id == a_match['home_team_id'] else pen_b,
                        'pen_away':      pen_b if winner_id == a_match['home_team_id'] else pen_a,
                        'winner':        winner_name,
                    })

                # Crea le partite del turno successivo
                random.shuffle(winners)
                for i in range(0, len(winners), 2):
                    if i + 1 >= len(winners):
                        break
                    h = winners[i]
                    a = winners[i + 1]
                    cur.execute("""
                        INSERT INTO matches
                          (season, round, home_team_id, away_team_id, competition, coppa_leg)
                        VALUES (?, ?, ?, ?, 'coppa_ko', 'andata')
                    """, (season, next_andata, h, a))
                    cur.execute("""
                        INSERT INTO matches
                          (season, round, home_team_id, away_team_id, competition, coppa_leg)
                        VALUES (?, ?, ?, ?, 'coppa_ko', 'ritorno')
                    """, (season, next_rit, a, h))

                conn.commit()
                conn.close()
                return {
                    'stage':     next_stage,
                    'teams':     len(winners),
                    'summaries': summaries
                }

        conn.close()
        return None

    # ──────────────────────────────────────────────────────────
    # STATO TABELLONE
    # ──────────────────────────────────────────────────────────
    def get_coppa_bracket(self, season: int) -> Dict:
        """
        Restituisce il tabellone completo per la visualizzazione frontend.
        Per ogni turno con partite esistenti, raggruppa andata e ritorno
        e mostra il risultato aggregato.
        """
        conn = self.db.connect()
        cur  = conn.cursor()
        cur.execute("""
            SELECT m.*, ht.name as home_name, at.name as away_name
            FROM matches m
            JOIN teams ht ON m.home_team_id = ht.id
            JOIN teams at ON m.away_team_id = at.id
            WHERE m.season = ? AND m.competition = 'coppa_ko'
            ORDER BY m.round, m.id
        """, (season,))
        all_matches = [dict(r) for r in cur.fetchall()]
        conn.close()

        # Raggruppa per stage
        bracket = {}
        for m in all_matches:
            stage, leg = _ROUND_TO_STAGE.get(m['round'], ('?', '?'))
            if stage not in bracket:
                bracket[stage] = {}

            # Chiave abbinamento: coppia di squadre (ordinata per consistenza)
            pair_key = tuple(sorted([m['home_team_id'], m['away_team_id']]))
            if pair_key not in bracket[stage]:
                bracket[stage][pair_key] = {'andata': None, 'ritorno': None, 'teams': pair_key}

            entry = {
                'home':       m['home_name'],
                'away':       m['away_name'],
                'home_score': m['home_score'],
                'away_score': m['away_score'],
                'played':     bool(m['played']),
                'round':      m['round'],
            }
            bracket[stage][pair_key][leg] = entry

        # Converti in lista e aggiungi info aggregata
        result = {}
        for stage, pairs in bracket.items():
            result[stage] = []
            for pair_key, data in pairs.items():
                andata  = data.get('andata')  or {}
                ritorno = data.get('ritorno') or {}

                # Calcola aggregato se entrambe giocate
                agg_info = None
                if andata.get('played') and ritorno.get('played'):
                    a_hs = andata.get('home_score', 0)  or 0
                    a_as = andata.get('away_score', 0)  or 0
                    r_hs = ritorno.get('home_score', 0) or 0
                    r_as = ritorno.get('away_score', 0) or 0
                    # team_home_andata = andata['home']
                    gol_ha = a_hs + r_as   # gol totali squadra casa-andata
                    gol_aa = a_as + r_hs   # gol totali squadra casa-ritorno
                    traf_ha= r_as          # gol in trasferta squadra A
                    traf_aa= a_as          # gol in trasferta squadra B
                    parita = (gol_ha == gol_aa)
                    traf_ok= parita and (traf_ha != traf_aa)
                    rigori = parita and not traf_ok

                    if not parita:
                        winner = andata.get('home') if gol_ha > gol_aa else andata.get('away')
                    elif traf_ok:
                        winner = andata.get('home') if traf_ha > traf_aa else andata.get('away')
                    else:
                        winner = '? (rigori)'

                    agg_info = {
                        'totale_home': gol_ha,
                        'totale_away': gol_aa,
                        'traf_home':   traf_ha,
                        'traf_away':   traf_aa,
                        'rigori':      rigori,
                        'winner':      winner,
                    }

                result[stage].append({
                    'andata':    andata,
                    'ritorno':   ritorno,
                    'aggregate': agg_info,
                })

        return result

    def get_coppa_winner(self, season: int) -> Optional[str]:
        """
        Restituisce il nome della vincitrice della Coppa Nazionale.
        La vincitrice è la squadra che supera il turno della Finale.
        """
        conn = self.db.connect()
        cur  = conn.cursor()

        andata_r, ritorno_r = COPPA_ROUNDS['Finale']

        cur.execute("""
            SELECT m.home_team_id, m.away_team_id, m.home_score, m.away_score
            FROM matches m
            WHERE m.season=? AND m.competition='coppa_ko' AND m.round=? AND m.played=1
        """, (season, andata_r))
        andata = cur.fetchone()

        cur.execute("""
            SELECT m.home_team_id, m.away_team_id, m.home_score, m.away_score
            FROM matches m
            WHERE m.season=? AND m.competition='coppa_ko' AND m.round=? AND m.played=1
        """, (season, ritorno_r))
        ritorno = cur.fetchone()

        conn.close()

        if not andata or not ritorno:
            return None  # Finale non ancora completata

        andata  = dict(andata)
        ritorno = dict(ritorno)

        winner_id = self.decide_tie(
            {'home_id': andata['home_team_id'],  'away_id': andata['away_team_id'],
             'home_score': andata['home_score'], 'away_score': andata['away_score']},
            {'home_id': ritorno['home_team_id'], 'away_id': ritorno['away_team_id'],
             'home_score': ritorno['home_score'],'away_score': ritorno['away_score']},
        )

        # Recupera il nome
        conn = self.db.connect()
        cur  = conn.cursor()
        cur.execute("SELECT name FROM teams WHERE id = ?", (winner_id,))
        row = cur.fetchone()
        conn.close()
        return row['name'] if row else None

    def get_coppa_status(self, season: int) -> Dict:
        """
        Stato riassuntivo della coppa: turno corrente, prossime partite, ultimo risultato.
        Usato dalla dashboard e dalla vista Coppa.
        """
        conn = self.db.connect()
        cur  = conn.cursor()

        status = {'active': False, 'current_stage': None, 'next_matches': [], 'winner': None}

        # Vincitrice?
        winner = self.get_coppa_winner(season)
        if winner:
            status['winner'] = winner
            return status

        # Trova il turno corrente: il più avanzato con partite non ancora giocate
        for stage_name, (andata_r, ritorno_r) in COPPA_ROUNDS.items():
            cur.execute("""
                SELECT COUNT(*) as c FROM matches
                WHERE season=? AND competition='coppa_ko'
                  AND round IN (?, ?) AND played=0
            """, (season, andata_r, ritorno_r))
            pending = dict(cur.fetchone())['c']

            if pending > 0:
                status['active']        = True
                status['current_stage'] = stage_name

                # Prime 4 partite da giocare in questo turno
                cur.execute("""
                    SELECT m.round, m.coppa_leg,
                           ht.name as home_name, at.name as away_name,
                           m.played, m.home_score, m.away_score
                    FROM matches m
                    JOIN teams ht ON m.home_team_id = ht.id
                    JOIN teams at ON m.away_team_id = at.id
                    WHERE m.season=? AND m.competition='coppa_ko'
                      AND m.round IN (?, ?) AND m.played=0
                    ORDER BY m.round LIMIT 4
                """, (season, andata_r, ritorno_r))
                status['next_matches'] = [dict(r) for r in cur.fetchall()]
                break

        conn.close()
        return status
