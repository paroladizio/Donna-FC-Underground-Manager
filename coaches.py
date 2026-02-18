"""
DONNA FC: Underground Manager - Coach System
Sistema allenatrici completo con abilità speciali, mercato e palmares
"""

import random
from typing import Dict, List, Optional


# ═══════════════════════════════════════════════════════════════
#  DEFINIZIONI ABILITÀ SPECIALI
#  Ogni abilità ha un livello (tier) e un effetto numerico
#  che viene applicato durante la simulazione delle partite.
# ═══════════════════════════════════════════════════════════════

COACH_ABILITIES = {

    # ── TIER 1: Abilità professionali pulite ──────────────────
    'pressing_master': {
        'name': 'Maestra del Pressing',
        'tier': 1,
        'category': 'tactical',
        'description': 'Intensifica il pressing, recuperando più palloni a centrocampo.',
        'match_effect': {'attack_bonus': 5, 'opponent_morale_penalty': 5},
        'flavor': 'Ha fatto studiare ore di video di Klopp alla squadra.',
    },
    'set_piece_specialist': {
        'name': 'Specialista Calci Piazzati',
        'tier': 1,
        'category': 'tactical',
        'description': 'Allenamento ossessivo su corner e punizioni. +gol da fermo.',
        'match_effect': {'goal_bonus_pct': 0.12},
        'flavor': 'Porta un goniometro agli allenamenti. Sul serio.',
    },
    'fitness_guru': {
        'name': 'Guru del Fitness',
        'tier': 1,
        'category': 'physical',
        'description': 'La squadra rende al massimo anche a fine partita. -infortuni.',
        'match_effect': {'fitness_bonus': 10, 'injury_reduction': 0.3},
        'flavor': 'Impone smoothie di kale a colazione. Le giocatrici soffrono.',
    },
    'youth_developer': {
        'name': 'Scopritrice di Talenti',
        'tier': 1,
        'category': 'development',
        'description': 'Le giovani under-23 crescono il 50% più velocemente.',
        'match_effect': {'youth_growth_bonus': 0.5},
        'flavor': 'Ha un occhio infallibile per il talento grezzo.',
    },
    'motivator': {
        'name': 'Grande Motivatrice',
        'tier': 1,
        'category': 'psychological',
        'description': 'Il morale della squadra sale ogni settimana.',
        'match_effect': {'team_morale_bonus': 8, 'attack_bonus': 3},
        'flavor': 'Il suo discorso pre-partita fa venire i brividi. Letteralmente.',
    },
    'defensive_wall': {
        'name': 'Muro Difensivo',
        'tier': 1,
        'category': 'tactical',
        'description': 'Schema difensivo solido. Subisce meno gol in media.',
        'match_effect': {'defense_bonus': 12, 'goal_conceded_reduction': 0.15},
        'flavor': 'Il suo 5-4-1 fa addormentare gli spettatori. Ma funziona.',
    },

    # ── TIER 2: Abilità grigie / borderline ──────────────────
    'mind_games': {
        'name': 'Giochi Mentali',
        'tier': 2,
        'category': 'psychological',
        'description': 'Destabilizza le avversarie con dichiarazioni provocatorie pre-partita.',
        'match_effect': {'opponent_morale_penalty': 12, 'attack_bonus': 5},
        'flavor': '"Non ho rilasciato dichiarazioni." — Le ha rilasciate.',
    },
    'scout_network': {
        'name': 'Rete di Spie',
        'tier': 2,
        'category': 'intelligence',
        'description': 'Conosce sempre la formazione avversaria in anticipo.',
        'match_effect': {'tactical_advantage': 8, 'defense_bonus': 8},
        'flavor': 'Ha contatti in ogni spogliatoio d\'Italia. Metodo tutto suo.',
    },
    'transfer_fixer': {
        'name': 'Fixer di Mercato',
        'tier': 2,
        'category': 'market',
        'description': 'Sconto del 15% su tutti gli acquisti. Sa come trattare.',
        'match_effect': {'transfer_discount': 0.15},
        'flavor': 'Conosce agenti che conosco agenti. Catena infinita.',
    },
    'pressure_cooker': {
        'name': 'Pentola a Pressione',
        'tier': 2,
        'category': 'psychological',
        'description': 'Nei finali di partita la squadra esplode. +forza nell\'ultimo quarto.',
        'match_effect': {'late_game_attack_bonus': 15, 'late_game_fitness_bonus': 10},
        'flavor': 'Il suo urlo a fine partita si sente dal parcheggio.',
    },
    'referee_charmer': {
        'name': 'Ammalia-Arbitri',
        'tier': 2,
        'category': 'grey',
        'description': 'Gli arbitri tendono ad essere... comprensivi. Perché? Non si sa.',
        'match_effect': {'foul_reduction': 0.2, 'card_reduction': 0.25},
        'flavor': 'Porta sempre una bottiglia di vino alla quarta ufficiale.',
    },

    # ── TIER 3: Abilità underground / illegali ────────────────
    'fixer': {
        'name': 'La Aggiustatrice',
        'tier': 3,
        'category': 'underground',
        'description': 'Combina partite con una probabilità maggiore. Contatti oscuri garantiti.',
        'match_effect': {'fix_match_bonus': 0.20, 'scandal_risk': 0.10},
        'flavor': 'Il suo telefono ha due SIM. Una è criptata. L\'altra anche.',
        'reputation_required': 30,
    },
    'doping_queen': {
        'name': 'Regina del Doping',
        'tier': 3,
        'category': 'underground',
        'description': 'Somministra sostanze "vitaminiche" che migliorano le prestazioni.',
        'match_effect': {'fitness_bonus': 25, 'attack_bonus': 10, 'scandal_risk': 0.15},
        'flavor': 'Le sue vitamine non passano i test antidoping. Coincidenza.',
        'reputation_required': 25,
    },
    'mob_connections': {
        'name': 'Connessioni con la Mala',
        'tier': 3,
        'category': 'underground',
        'description': 'Sconto del 30% sulle operazioni underground. La criminalità rispetta.',
        'match_effect': {'underground_cost_discount': 0.30, 'intimidation_bonus': 15},
        'flavor': 'Don Salvatore la chiama "zietta". Nessuno ride.',
        'reputation_required': 20,
    },
    'blackmail_artist': {
        'name': 'Artista del Ricatto',
        'tier': 3,
        'category': 'underground',
        'description': 'Può acquisire giocatrici avversarie tramite ricatto. Efficace.',
        'match_effect': {'blackmail_success_bonus': 0.25, 'loyalty_risk': -10},
        'flavor': 'Ha un hard disk. Pieno. Non chiedere.',
        'reputation_required': 15,
    },
    'phantom_accountant': {
        'name': 'Contabile Fantasma',
        'tier': 3,
        'category': 'underground',
        'description': 'Il riciclaggio di denaro perde solo il 10% invece del 30%.',
        'match_effect': {'launder_efficiency': 0.90},  # recupera 90% invece di 70%
        'flavor': 'Parla di "ottimizzazione fiscale creativa". La GdF non ride.',
        'reputation_required': 18,
    },
}


# ═══════════════════════════════════════════════════════════════
#  GENERATORE ALLENATRICI
# ═══════════════════════════════════════════════════════════════

import os as _os

def _load_names_from_file(filename: str, fallback: list) -> list:
    """Carica una lista di nomi dal file txt nella stessa cartella del modulo."""
    try:
        base = _os.path.dirname(_os.path.abspath(__file__))
        path = _os.path.join(base, filename)
        lines = [l.strip() for l in open(path, encoding='utf-8').read().splitlines() if l.strip()]
        # Per i nomi prende solo la prima parola (evita nomi composti come "Federica Anna Maria")
        if filename == 'Nomi.txt':
            lines = [l.split()[0] for l in lines]
        # Per i cognomi filtra quelli troppo lunghi o con caratteri speciali
        if filename == 'Cognomi.txt':
            lines = [l for l in lines if len(l) < 25 and '\x80' not in l and 'â' not in l]
        return lines if lines else fallback
    except Exception:
        return fallback

# Carica nomi e cognomi dai file txt (con fallback hardcoded per sicurezza)
NOMI_ALLENATRICI   = _load_names_from_file('Nomi.txt',    ['Lucia','Marta','Paola','Carla','Daniela','Roberta','Cristina','Federica','Beatrice','Silvia'])
COGNOMI_ALLENATRICI= _load_names_from_file('Cognomi.txt', ['Marini','Ferretti','De Santis','Lombardi','Gentile','Moretti','Pellegrini','Russo','Valentini','Esposito'])

# Squadre di fantasia dove le allenatrici hanno lavorato in passato
SQUADRE_PASSATE = [
    'FC Napoli Femminile', 'Roma Calcio D', 'Milan Academy W', 'Juve Girls',
    'Fiorentina Rosa', 'Inter Donne', 'Lazio Femminile', 'Atalanta W',
    'Palermo Rosa', 'Catania Calcio D', 'Bari Women FC', 'Torino Ragazze',
    'Cagliari Calcio W', 'Verona Pink', 'Bologna Calcio D', 'Genova United W',
    'Sampdoria Girls', 'Pescara Rosa', 'Perugia Women', 'Siena Calcio D',
    'Nacional Lisboa W', 'Atletico Madrid Fem', 'Lyon Féminin B',
    'Olympique Marseille W', 'Ajax Ladies', 'Chelsea W Academy',
]

# Trofei che le allenatrici possono aver vinto in passato
TROFEI_DISPONIBILI = [
    'Campionato Serie A (simulato)',
    'Coppa Nazionale Underground',
    'Supercoppa di Lega',
    'Torneo Internazionale Femminile',
    'Campionato Serie B (simulato)',
    'Coppa Regionale',
    'Trofeo dell\'Estate',
    'Playoff Promozione',
]

# Filosofie di gioco (aggiunge colore alla scheda)
FILOSOFIE = [
    'Calcio offensivo, pressing alto, niente calcio lungo.',
    'Difesa solida prima di tutto. Il gol arriva da sé.',
    'Possesso palla e pazienz a. Prima o poi cedono.',
    'Verticalità e velocità. Il contropiede è un\'arte.',
    'Disciplina tattica ferrea. La creatività è sopravvalutata.',
    'Il morale è tutto. Una squadra felice vince.',
    'L\'intensità fisica decide le partite. Gambe, gambe, gambe.',
    'Calcio totale: tutte attaccano, tutte difendono.',
    'Pragmatismo puro. Vince chi segna un gol in più.',
    'Dati e statistiche. L\'intuito è per i dilettanti.',
]


class CoachGenerator:
    """Genera allenatrici casuali con caratteristiche coerenti."""

    @staticmethod
    def generate(
        quality: str = 'average',
        allow_underground: bool = False
    ) -> Dict:
        """
        Genera una singola allenatrice.

        quality: 'elite' | 'good' | 'average' | 'poor'
        allow_underground: se True, può avere abilità di tier 3
        """

        # Range di attributi per qualità
        quality_map = {
            'elite':   {'overall': (80, 95), 'salary': (80000, 150000), 'rep': (65, 90)},
            'good':    {'overall': (65, 80), 'salary': (40000, 80000),  'rep': (50, 70)},
            'average': {'overall': (50, 65), 'salary': (15000, 40000),  'rep': (35, 55)},
            'poor':    {'overall': (35, 50), 'salary': (5000, 15000),   'rep': (20, 40)},
        }
        cfg = quality_map.get(quality, quality_map['average'])

        name    = random.choice(NOMI_ALLENATRICI)
        surname = random.choice(COGNOMI_ALLENATRICI)
        age     = random.randint(35, 62)
        overall = random.randint(*cfg['overall'])
        salary  = random.randint(*cfg['salary'])
        reputation = random.randint(*cfg['rep'])

        # Seleziona abilità speciale
        ability = CoachGenerator._pick_ability(overall, reputation, allow_underground)

        # Genera palmares storico
        palmares = CoachGenerator._generate_palmares(overall, age)

        # Esperienze precedenti
        exp_clubs = CoachGenerator._generate_experience(age, overall)

        return {
            'name':           name,
            'surname':        surname,
            'age':            age,
            'nationality':    'ITA',
            'overall':        overall,
            'salary':         salary,
            'reputation':     reputation,
            'contract_years': random.randint(1, 4),
            'special_ability':ability,
            'ability_data':   COACH_ABILITIES.get(ability, {}),
            'philosophy':     random.choice(FILOSOFIE),
            'previous_clubs': exp_clubs,
            'palmares':       palmares,
            'team_id':        None,
            'morale_bonus':   random.randint(0, 15),   # bonus morale fisso che applica sempre
            'tactical_bonus': random.randint(0, 10),   # bonus tattico generico
        }

    @staticmethod
    def _pick_ability(overall: int, reputation: int, allow_underground: bool) -> str:
        """Sceglie l'abilità speciale in base al profilo dell'allenatrice."""

        # Filtra abilità disponibili per tier
        eligible = []
        for ability_id, data in COACH_ABILITIES.items():
            tier = data['tier']
            if tier == 3:
                # Abilità underground: solo se permesso e reputazione bassa
                if allow_underground and reputation <= data.get('reputation_required', 30):
                    eligible.append(ability_id)
            elif tier == 2:
                # Abilità grigie: solo se overall decente
                if overall >= 55:
                    eligible.append(ability_id)
            else:
                # Tier 1: sempre disponibili
                eligible.append(ability_id)

        if not eligible:
            eligible = [k for k, v in COACH_ABILITIES.items() if v['tier'] == 1]

        return random.choice(eligible)

    @staticmethod
    def _generate_palmares(overall: int, age: int) -> List[Dict]:
        """Genera la lista di trofei vinti nella carriera."""
        # Più overall e più anziana → più probabilità di aver vinto qualcosa
        max_trophies = max(0, (overall - 50) // 10 + (age - 40) // 5)
        num_trophies = random.randint(0, max_trophies)

        trophies = []
        used_years = set()
        current_year = 2025

        for _ in range(num_trophies):
            year = random.randint(current_year - (age - 30), current_year - 1)
            if year in used_years:
                continue
            used_years.add(year)
            club = random.choice(SQUADRE_PASSATE)
            trophy = random.choice(TROFEI_DISPONIBILI)
            trophies.append({
                'year':   year,
                'trophy': trophy,
                'club':   club,
            })

        trophies.sort(key=lambda x: x['year'], reverse=True)
        return trophies

    @staticmethod
    def _generate_experience(age: int, overall: int) -> List[Dict]:
        """Genera esperienze professionali passate."""
        # Anni di carriera stimati
        career_years = max(2, age - 33)
        num_clubs = min(career_years // 2, 6)
        num_clubs = max(1, num_clubs)

        clubs = random.sample(SQUADRE_PASSATE, min(num_clubs, len(SQUADRE_PASSATE)))
        experience = []
        year = 2025

        for club in clubs:
            duration = random.randint(1, 4)
            experience.append({
                'club':      club,
                'from_year': year - duration,
                'to_year':   year,
                'role':      random.choice(['Allenatrice', 'Vice-allenatrice', 'Allenatrice in seconda']),
            })
            year -= duration + random.randint(0, 1)

        return experience


# ═══════════════════════════════════════════════════════════════
#  SISTEMA ALLENATRICI
# ═══════════════════════════════════════════════════════════════

class CoachSystem:
    """
    Gestisce tutto ciò che riguarda le allenatrici:
    - database (creazione tabelle, CRUD)
    - effetti sulle partite
    - mercato allenatrici
    - classifica allenatrici
    """

    def __init__(self, db_manager):
        self.db = db_manager
        self._init_tables()

    # ── Setup database ────────────────────────────────────────

    def _init_tables(self):
        """Crea le tabelle necessarie per le allenatrici."""
        conn = self.db.connect()
        cur  = conn.cursor()
        cur.executescript("""

            -- Tabella principale allenatrici
            CREATE TABLE IF NOT EXISTS coaches (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                name             TEXT NOT NULL,
                surname          TEXT NOT NULL,
                age              INTEGER,
                nationality      TEXT DEFAULT 'ITA',
                overall          INTEGER,
                salary           REAL,
                reputation       INTEGER DEFAULT 50,
                contract_years   INTEGER DEFAULT 2,
                special_ability  TEXT,
                philosophy       TEXT,
                morale_bonus     INTEGER DEFAULT 0,
                tactical_bonus   INTEGER DEFAULT 0,
                team_id          INTEGER,
                on_market        INTEGER DEFAULT 1,
                seasons_at_club  INTEGER DEFAULT 0,
                FOREIGN KEY (team_id) REFERENCES teams(id)
            );

            -- Palmares (trofei vinti nella carriera)
            CREATE TABLE IF NOT EXISTS coach_palmares (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                coach_id  INTEGER,
                year      INTEGER,
                trophy    TEXT,
                club      TEXT,
                FOREIGN KEY (coach_id) REFERENCES coaches(id)
            );

            -- Esperienze professionali passate
            CREATE TABLE IF NOT EXISTS coach_experience (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                coach_id  INTEGER,
                club      TEXT,
                from_year INTEGER,
                to_year   INTEGER,
                role      TEXT,
                FOREIGN KEY (coach_id) REFERENCES coaches(id)
            );

            -- Statistiche stagionali delle allenatrici
            CREATE TABLE IF NOT EXISTS coach_stats (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                coach_id      INTEGER,
                team_id       INTEGER,
                season        INTEGER,
                wins          INTEGER DEFAULT 0,
                draws         INTEGER DEFAULT 0,
                losses        INTEGER DEFAULT 0,
                goals_for     INTEGER DEFAULT 0,
                goals_against INTEGER DEFAULT 0,
                trophies      INTEGER DEFAULT 0,
                FOREIGN KEY (coach_id) REFERENCES coaches(id)
            );

        """)
        conn.commit()
        conn.close()

    # ── Creazione allenatrice nel DB ──────────────────────────

    def create_coach(self, data: Dict, team_id: Optional[int] = None) -> int:
        """Salva una nuova allenatrice nel database e restituisce il suo ID."""
        conn = self.db.connect()
        cur  = conn.cursor()

        cur.execute("""
            INSERT INTO coaches
                (name, surname, age, nationality, overall, salary, reputation,
                 contract_years, special_ability, philosophy,
                 morale_bonus, tactical_bonus, team_id, on_market)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            data['name'], data['surname'], data['age'], data['nationality'],
            data['overall'], data['salary'], data['reputation'],
            data['contract_years'], data['special_ability'],
            data['philosophy'], data['morale_bonus'], data['tactical_bonus'],
            team_id, 0 if team_id else 1,
        ))

        coach_id = cur.lastrowid

        # Salva palmares
        for trophy in data.get('palmares', []):
            cur.execute("""
                INSERT INTO coach_palmares (coach_id, year, trophy, club)
                VALUES (?,?,?,?)
            """, (coach_id, trophy['year'], trophy['trophy'], trophy['club']))

        # Salva esperienze
        for exp in data.get('previous_clubs', []):
            cur.execute("""
                INSERT INTO coach_experience (coach_id, club, from_year, to_year, role)
                VALUES (?,?,?,?,?)
            """, (coach_id, exp['club'], exp['from_year'], exp['to_year'], exp['role']))

        conn.commit()
        conn.close()
        return coach_id

    # ── Lettura dati allenatrice ──────────────────────────────

    def get_coach(self, coach_id: int) -> Optional[Dict]:
        """Recupera tutti i dati di un'allenatrice (scheda completa)."""
        conn = self.db.connect()
        cur  = conn.cursor()

        cur.execute("SELECT * FROM coaches WHERE id=?", (coach_id,))
        row = cur.fetchone()
        if not row:
            conn.close()
            return None

        coach = dict(row)

        # Aggiunge dati abilità speciale
        coach['ability_data'] = COACH_ABILITIES.get(coach['special_ability'], {})

        # Palmares
        cur.execute(
            "SELECT * FROM coach_palmares WHERE coach_id=? ORDER BY year DESC",
            (coach_id,)
        )
        coach['palmares'] = [dict(r) for r in cur.fetchall()]

        # Esperienze
        cur.execute(
            "SELECT * FROM coach_experience WHERE coach_id=? ORDER BY to_year DESC",
            (coach_id,)
        )
        coach['experience'] = [dict(r) for r in cur.fetchall()]

        # Statistiche stagionali
        cur.execute(
            "SELECT * FROM coach_stats WHERE coach_id=? ORDER BY season DESC",
            (coach_id,)
        )
        coach['season_stats'] = [dict(r) for r in cur.fetchall()]

        # Squadra attuale
        if coach.get('team_id'):
            cur.execute("SELECT name FROM teams WHERE id=?", (coach['team_id'],))
            t = cur.fetchone()
            coach['team_name'] = t['name'] if t else None
        else:
            coach['team_name'] = None

        conn.close()
        return coach

    def get_team_coach(self, team_id: int) -> Optional[Dict]:
        """Restituisce l'allenatrice attiva di una squadra."""
        conn = self.db.connect()
        cur  = conn.cursor()
        cur.execute("SELECT id FROM coaches WHERE team_id=?", (team_id,))
        row = cur.fetchone()
        conn.close()

        if row:
            return self.get_coach(row['id'])
        return None

    # ── Mercato allenatrici ───────────────────────────────────

    def get_market_coaches(self, limit: int = 20) -> List[Dict]:
        """Elenco allenatrici disponibili sul mercato."""
        conn = self.db.connect()
        cur  = conn.cursor()
        cur.execute("""
            SELECT id FROM coaches
            WHERE on_market=1 OR team_id IS NULL
            ORDER BY overall DESC
            LIMIT ?
        """, (limit,))
        ids = [r[0] for r in cur.fetchall()]
        conn.close()

        return [self.get_coach(cid) for cid in ids]

    def hire_coach(self, coach_id: int, team_id: int) -> Dict:
        """
        Ingaggia un'allenatrice per una squadra.
        Controlla il budget e licenzia quella precedente se presente.
        """
        coach = self.get_coach(coach_id)
        if not coach:
            return {'success': False, 'message': 'Allenatrice non trovata.'}

        team = self.db.get_team(team_id)
        if not team:
            return {'success': False, 'message': 'Squadra non trovata.'}

        # Costo ingaggio: stipendio annuale anticipato (primo mese)
        ingaggio_cost = coach['salary']
        if team['budget'] < ingaggio_cost:
            return {
                'success': False,
                'message': f"Budget insufficiente! Servono €{ingaggio_cost:,.0f} per il primo pagamento.",
                'required': ingaggio_cost,
                'available': team['budget'],
            }

        conn = self.db.connect()
        cur  = conn.cursor()

        # Licenzia allenatrice precedente (se esiste)
        cur.execute("SELECT id, name, surname FROM coaches WHERE team_id=?", (team_id,))
        old = cur.fetchone()
        if old:
            cur.execute(
                "UPDATE coaches SET team_id=NULL, on_market=1, seasons_at_club=0 WHERE id=?",
                (old['id'],)
            )
            self.db.add_news(
                f"🚪 Esonero: {old['name']} {old['surname']}",
                f"{old['name']} {old['surname']} lascia la panchina di {team['name']}.",
                'coach'
            )

        # Ingaggia nuova allenatrice
        cur.execute("""
            UPDATE coaches SET team_id=?, on_market=0, seasons_at_club=0 WHERE id=?
        """, (team_id, coach_id))

        # Sottrai costo ingaggio
        self.db.update_team_budget(team_id, -ingaggio_cost)

        conn.commit()
        conn.close()

        # Applica bonus morale immediato
        self._apply_morale_boost(team_id, coach.get('morale_bonus', 0))

        ability_name = coach.get('ability_data', {}).get('name', coach['special_ability'])
        self.db.add_news(
            f"🎽 NUOVA ALLENATRICE! {coach['name']} {coach['surname']}",
            f"{team['name']} ingaggia {coach['name']} {coach['surname']} "
            f"(Overall {coach['overall']}, abilità: {ability_name}). "
            f"Costo ingaggio: €{ingaggio_cost:,.0f}.",
            'coach'
        )

        return {
            'success': True,
            'message': f"✅ {coach['name']} {coach['surname']} è la nuova allenatrice!",
            'coach': coach,
            'cost': ingaggio_cost,
        }

    def fire_coach(self, team_id: int) -> Dict:
        """Licenzia l'allenatrice attuale (con buonuscita)."""
        coach = self.get_team_coach(team_id)
        if not coach:
            return {'success': False, 'message': 'Nessuna allenatrice da licenziare.'}

        # Buonuscita = 1 mese di stipendio per ogni anno di contratto rimasto
        severance = coach['salary'] * max(1, coach['contract_years'] - coach['seasons_at_club'])
        team = self.db.get_team(team_id)

        conn = self.db.connect()
        cur  = conn.cursor()
        cur.execute(
            "UPDATE coaches SET team_id=NULL, on_market=1, seasons_at_club=0 WHERE id=?",
            (coach['id'],)
        )
        conn.commit()
        conn.close()

        self.db.update_team_budget(team_id, -severance)

        self.db.add_news(
            f"🚪 Esonero: {coach['name']} {coach['surname']}",
            f"{team['name']} esonera {coach['name']} {coach['surname']}. "
            f"Buonuscita: €{severance:,.0f}.",
            'coach'
        )

        return {
            'success': True,
            'message': f"👋 {coach['name']} {coach['surname']} esonerata.",
            'severance': severance,
        }

    # ── Effetti sulle partite ─────────────────────────────────

    def get_match_modifiers(self, team_id: int) -> Dict:
        """
        Calcola i modificatori che l'allenatrice applica a una partita.
        Viene chiamato dal MatchSimulator prima di simulare.

        Restituisce un dizionario con i bonus da applicare.
        """
        coach = self.get_team_coach(team_id)

        # Valori di default (nessuna allenatrice = nessun bonus)
        modifiers = {
            'attack_bonus':            0,
            'defense_bonus':           0,
            'goal_bonus_pct':          0.0,
            'goal_conceded_reduction': 0.0,
            'fitness_bonus':           0,
            'opponent_morale_penalty': 0,
            'tactical_advantage':      0,
            'late_game_attack_bonus':  0,
            'foul_reduction':          0.0,
            'card_reduction':          0.0,
            'fix_match_bonus':         0.0,
            'underground_cost_discount': 0.0,
            'scandal_risk':            0.0,
            'launder_efficiency_bonus': 0.0,
        }

        if not coach:
            return modifiers

        # Bonus base da overall dell'allenatrice (sempre attivo)
        overall_factor = (coach['overall'] - 50) / 100  # es. overall 70 → +0.20
        modifiers['attack_bonus']  += int(overall_factor * 8)
        modifiers['defense_bonus'] += int(overall_factor * 8)
        modifiers['fitness_bonus'] += coach.get('morale_bonus', 0) // 2

        # Applica effetti dell'abilità speciale
        ability_id   = coach.get('special_ability', '')
        ability_data = COACH_ABILITIES.get(ability_id, {})
        effects      = ability_data.get('match_effect', {})

        for key, value in effects.items():
            if key in modifiers:
                modifiers[key] += value

        # Bonus tattico generico
        modifiers['tactical_advantage'] += coach.get('tactical_bonus', 0)

        return modifiers

    def apply_pregame_effects(self, team_id: int) -> Dict:
        """
        Applica gli effetti che avvengono PRIMA della partita
        (morale boost, fitness, ecc.).
        Chiamato da game_engine prima di ogni match.
        """
        coach = self.get_team_coach(team_id)
        if not coach:
            return {'applied': False}

        ability_id = coach.get('special_ability', '')
        applied    = []

        # Bonus morale pre-partita (da abilità 'motivator')
        if ability_id == 'motivator':
            self._apply_morale_boost(team_id, 10)
            applied.append('Morale boost pre-partita (+10)')

        # Fitness boost (fitness_guru)
        if ability_id == 'fitness_guru':
            self._apply_fitness_boost(team_id, 8)
            applied.append('Fitness boost pre-partita (+8)')

        # Doping (doping_queen)
        if ability_id == 'doping_queen':
            self._apply_fitness_boost(team_id, 20)
            applied.append('🧪 Sostanze "vitaminiche" somministrate (+20 fitness)')

        return {'applied': True, 'effects': applied, 'coach': coach['name'] + ' ' + coach['surname']}

    # ── Classifica allenatrici ────────────────────────────────

    def get_coaches_ranking(self, season: int) -> List[Dict]:
        """
        Genera la classifica delle allenatrici in base ai risultati
        della stagione corrente.
        """
        conn = self.db.connect()
        cur  = conn.cursor()

        # Per ogni allenatrice con una squadra, calcola W/D/L dalla classifica
        cur.execute("SELECT id, team_id FROM coaches WHERE team_id IS NOT NULL")
        coaches_with_teams = [(r['id'], r['team_id']) for r in cur.fetchall()]
        conn.close()

        ranking = []
        for coach_id, team_id in coaches_with_teams:
            coach = self.get_coach(coach_id)
            if not coach:
                continue

            # Leggi i risultati della squadra in questa stagione
            standings = self.db.get_standings(season)
            team_row  = next((s for s in standings if s['id'] == team_id), None)

            if team_row:
                points = team_row['points']
                wins   = team_row['wins']
                draws  = team_row['draws']
                losses = team_row['losses']
                gd     = team_row['goal_diff']
            else:
                points = wins = draws = losses = gd = 0

            ranking.append({
                'coach_id':       coach_id,
                'name':           f"{coach['name']} {coach['surname']}",
                'overall':        coach['overall'],
                'team_name':      coach.get('team_name', '—'),
                'special_ability':coach.get('ability_data', {}).get('name', '—'),
                'points':         points,
                'wins':           wins,
                'draws':          draws,
                'losses':         losses,
                'goal_diff':      gd,
                'trophies':       len(coach.get('palmares', [])),
                'reputation':     coach['reputation'],
            })

        # Ordina per punti → differenza reti → reputazione
        ranking.sort(
            key=lambda x: (x['points'], x['goal_diff'], x['reputation']),
            reverse=True
        )

        for i, entry in enumerate(ranking, 1):
            entry['rank'] = i

        return ranking

    # ── Aggiornamento stagionale ──────────────────────────────

    def end_of_season_update(self, season: int):
        """
        Aggiorna le statistiche stagionali di tutte le allenatrici.
        Chiamato da game_engine a fine stagione.
        """
        conn = self.db.connect()
        cur  = conn.cursor()
        cur.execute("SELECT id, team_id FROM coaches WHERE team_id IS NOT NULL")
        coaches = [(r['id'], r['team_id']) for r in cur.fetchall()]
        conn.close()

        for coach_id, team_id in coaches:
            standings = self.db.get_standings(season)
            team_row  = next((s for s in standings if s['id'] == team_id), None)
            if not team_row:
                continue

            conn = self.db.connect()
            cur  = conn.cursor()
            cur.execute("""
                INSERT OR REPLACE INTO coach_stats
                    (coach_id, team_id, season, wins, draws, losses,
                     goals_for, goals_against)
                VALUES (?,?,?,?,?,?,?,?)
            """, (
                coach_id, team_id, season,
                team_row['wins'], team_row['draws'], team_row['losses'],
                team_row['goals_for'], team_row['goals_against'],
            ))
            # Incrementa stagioni al club
            cur.execute(
                "UPDATE coaches SET seasons_at_club = seasons_at_club + 1 WHERE id=?",
                (coach_id,)
            )
            conn.commit()
            conn.close()

    # ── Pagamento stipendi ────────────────────────────────────

    def pay_weekly_salary(self, team_id: int):
        """
        Paga lo stipendio settimanale dell'allenatrice.
        Chiamato ogni turno da game_engine.
        """
        coach = self.get_team_coach(team_id)
        if not coach:
            return

        # Stipendio mensile diviso in 4 settimane
        weekly = coach['salary'] / 4
        self.db.update_team_budget(team_id, -weekly)

    # ── Generazione iniziale (tutti i team) ──────────────────

    def generate_coaches_for_all_teams(self):
        """
        Genera e assegna un'allenatrice a ogni squadra esistente nel DB.
        Chiamato da game_engine durante initialize_new_game().
        """
        conn = self.db.connect()
        cur  = conn.cursor()
        cur.execute("SELECT id, serie FROM teams")
        teams = [(r['id'], r['serie']) for r in cur.fetchall()]
        conn.close()

        # Mappa qualità allenatrice per serie
        quality_map = {'A': 'good', 'B': 'average', 'C': 'average', 'D': 'poor'}
        # Le allenatrici underground hanno bassa reputazione nelle serie inferiori
        underground_map = {'A': False, 'B': False, 'C': True, 'D': True}

        for team_id, serie in teams:
            quality     = quality_map.get(serie, 'average')
            allow_under = underground_map.get(serie, False)

            data = CoachGenerator.generate(quality=quality, allow_underground=allow_under)
            self.create_coach(data, team_id=team_id)

    # ── Helpers interni ───────────────────────────────────────

    def _apply_morale_boost(self, team_id: int, amount: int):
        """Aumenta il morale di tutte le giocatrici della squadra."""
        conn = self.db.connect()
        cur  = conn.cursor()
        cur.execute("""
            UPDATE players
            SET morale = MIN(100, morale + ?)
            WHERE team_id = ?
        """, (amount, team_id))
        conn.commit()
        conn.close()

    def _apply_fitness_boost(self, team_id: int, amount: int):
        """Aumenta il fitness delle prime 11 giocatrici della squadra."""
        players = self.db.get_team_players(team_id)
        conn    = self.db.connect()
        cur     = conn.cursor()
        for p in players[:11]:
            cur.execute("""
                UPDATE players
                SET fitness = MIN(100, fitness + ?)
                WHERE id = ?
            """, (amount, p['id']))
        conn.commit()
        conn.close()
