"""
DONNA FC: Underground Manager - Game Engine v4
4 Serie (A/B/C/D) + Coppa Nazionale + Sistema Allenatrici
"""

from database import DatabaseManager
from player_generator import PlayerGenerator
from match_simulator import MatchEngine
from underground import UndergroundSystem, ReputationSystem
from transfer_market import TransferMarket
from injuries_cards import InjuryCardsSystem
from sponsors import SponsorSystem
from training_system import TrainingSystem
from tactics_system import TacticsSystem
from statistics_system import StatisticsSystem
from player_profile import PlayerProfileSystem
from league_system import LeagueManager, CoppaManager, generate_all_team_names
from coaches import CoachSystem          # ← NUOVO
import random
from typing import Dict, List, Optional


class GameEngine:

    def __init__(self, db_path: str = "donna_fc.db"):
        self.db              = DatabaseManager(db_path)
        self._migrate_db()
        self.match_engine    = MatchEngine(self.db)
        self.underground     = UndergroundSystem(self.db)
        self.player_gen      = PlayerGenerator()
        self.transfer_market = TransferMarket(self.db)
        self.injury_system   = InjuryCardsSystem(self.db)
        self.sponsor_system  = SponsorSystem(self.db)
        self.training_system = TrainingSystem(self.db)
        self.tactics_system  = TacticsSystem(self.db)
        self.stats_system    = StatisticsSystem(self.db)
        self.profile_system  = PlayerProfileSystem(self.db)
        self.league_manager  = LeagueManager(self.db)
        self.coppa_manager   = CoppaManager(self.db)
        self.coach_system    = CoachSystem(self.db)   # ← NUOVO

    # ── Migrazione DB ────────────────────────────────────────
    def _migrate_db(self):
        conn = self.db.connect()
        cur  = conn.cursor()
        cur.executescript("""
            CREATE TABLE IF NOT EXISTS training_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                player_id INTEGER, training_type TEXT,
                start_week INTEGER, duration INTEGER, completed BOOLEAN DEFAULT 0,
                FOREIGN KEY (player_id) REFERENCES players(id)
            );
            CREATE TABLE IF NOT EXISTS team_tactics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                team_id INTEGER UNIQUE, formation TEXT DEFAULT '4-4-2',
                mentality TEXT DEFAULT 'balanced',
                FOREIGN KEY (team_id) REFERENCES teams(id)
            );
            CREATE TABLE IF NOT EXISTS team_sponsors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                team_id INTEGER, sponsor_name TEXT, sponsor_type TEXT,
                payment_per_week REAL, signed_week INTEGER, active BOOLEAN DEFAULT 1,
                FOREIGN KEY (team_id) REFERENCES teams(id)
            );
            CREATE TABLE IF NOT EXISTS injuries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                player_id INTEGER, injury_type TEXT, injury_name TEXT,
                duration_weeks INTEGER, remaining_weeks INTEGER, occurred_week INTEGER,
                FOREIGN KEY (player_id) REFERENCES players(id)
            );
        """)
        # Colonne opzionali (ignora errori se già esistono)
        for stmt in [
            "ALTER TABLE teams ADD COLUMN serie TEXT DEFAULT 'A'",
            "ALTER TABLE teams ADD COLUMN coppa_group TEXT DEFAULT NULL",
            "ALTER TABLE matches ADD COLUMN competition TEXT DEFAULT 'league'",
            "ALTER TABLE matches ADD COLUMN serie TEXT DEFAULT NULL",
            "ALTER TABLE matches ADD COLUMN coppa_group TEXT DEFAULT NULL",
            "ALTER TABLE matches ADD COLUMN coppa_leg TEXT DEFAULT NULL",
            "ALTER TABLE game_state ADD COLUMN current_competition TEXT DEFAULT 'league'",
            "ALTER TABLE game_state ADD COLUMN coppa_stage TEXT DEFAULT 'group'",
        ]:
            try:
                cur.execute(stmt)
            except Exception:
                pass
        conn.commit()
        conn.close()

    # ── Inizializza nuovo gioco ──────────────────────────────
    def initialize_new_game(self, player_team_name: str = "FC Underground Queens",
                            difficulty: str = 'normal') -> Dict:
        print("Inizializzazione nuovo gioco con 4 serie...")

        budget_map = {
            'easy':   (3000000, 1500000),
            'hard':   (500000,  2000000),
            'normal': (1500000, 1500000),
        }
        player_budget, ai_budget = budget_map.get(difficulty, (1500000, 1500000))

        series_teams   = generate_all_team_names(player_team_name)
        player_team_id = None

        for serie, teams in series_teams.items():
            for t in teams:
                is_player = (t['name'] == player_team_name)
                budget    = player_budget if is_player else ai_budget
                team_id   = self.db.create_team(t['name'], t['city'], budget, is_player, serie)

                if is_player:
                    player_team_id = team_id
                    self.db.update_team_budget(team_id, 100000, underground=True)

                print(f"   [Serie {serie}] {t['name']} ({t['quality']})")
                squad = self.player_gen.generate_team_squad(t['quality'])
                for p in squad:
                    p['team_id'] = team_id
                    self.db.create_player(p)

        if not player_team_id:
            conn = self.db.connect()
            cur  = conn.cursor()
            cur.execute("SELECT id FROM teams WHERE is_player_team=1 LIMIT 1")
            row  = cur.fetchone()
            conn.close()
            player_team_id = row['id'] if row else 1

        self.db.initialize_game_state(player_team_id)

        # ── Genera allenatrici per tutte le squadre ──────────
        print("   Generando allenatrici...")
        self.coach_system.generate_coaches_for_all_teams()

        # ── Calendari campionato e coppa ─────────────────────
        print("   Generando calendari campionato...")
        rounds = self.league_manager.generate_all_leagues(season=1)

        print("   Generando Coppa Nazionale...")
        coppa_info = self.coppa_manager.setup_coppa(season=1)

        self.db.add_news(
            "Benvenuta in DONNA FC: Underground Manager!",
            f"Hai preso il comando di {player_team_name} in Serie "
            f"{self._get_player_serie(player_team_id)}. "
            "Il campionato conta 4 serie da 10 squadre con promozioni e retrocessioni. "
            "La Coppa Nazionale attende tutte le 40 squadre.",
            'system'
        )
        print("Inizializzazione completata! 40 squadre, 4 serie, 1 coppa, allenatrici assegnate.")

        return {
            'player_team_id': player_team_id,
            'series':         {s: len(t) for s, t in series_teams.items()},
            'rounds':         rounds,
            'difficulty':     difficulty,
        }

    def _get_player_serie(self, team_id: int) -> str:
        conn = self.db.connect()
        cur  = conn.cursor()
        cur.execute("SELECT serie FROM teams WHERE id=?", (team_id,))
        row  = cur.fetchone()
        conn.close()
        return row['serie'] if row else 'A'

    # ── Dashboard ────────────────────────────────────────────
    def get_dashboard_data(self) -> Optional[Dict]:
        gs = self.db.get_game_state()
        if not gs:
            return None

        player_team = self.db.get_team(gs['player_team_id'])
        serie       = player_team.get('serie', 'A')
        standings   = self.league_manager.get_serie_standings(serie, gs['current_season'])
        position    = next(
            (i + 1 for i, t in enumerate(standings) if t['id'] == player_team['id']), None
        )

        # Prossima partita
        conn = self.db.connect()
        cur  = conn.cursor()
        cur.execute("""
            SELECT m.*, ht.name as home_name, at.name as away_name
            FROM matches m
            JOIN teams ht ON m.home_team_id = ht.id
            JOIN teams at ON m.away_team_id = at.id
            WHERE (m.home_team_id=? OR m.away_team_id=?)
              AND m.played=0 AND m.season=?
              AND m.competition IN ('league','coppa_group','coppa_ko')
            ORDER BY m.competition DESC, m.round
            LIMIT 1
        """, (player_team['id'], player_team['id'], gs['current_season']))
        nm_row     = cur.fetchone()
        next_match = dict(nm_row) if nm_row else None
        conn.close()

        recent_news = self.db.get_recent_news(5)
        rep_info    = ReputationSystem.get_reputation_level(player_team['reputation'])

        # Allenatrice squadra giocatore
        coach = self.coach_system.get_team_coach(gs['player_team_id'])

        return {
            'game_state': gs,
            'team':       player_team,
            'serie':      serie,
            'position':   position,
            'total_teams':len(standings),
            'next_match': next_match,
            'recent_news':recent_news,
            'reputation': {
                'value':   player_team['reputation'],
                'level':   rep_info['label'],
                'effects': rep_info['effects'],
            },
            'coach': coach,   # ← NUOVO: allenatrice nel dashboard
        }

    # ── Avanza turno ─────────────────────────────────────────
    def advance_to_next_match(self) -> Dict:
        gs = self.db.get_game_state()

        self._weekly_recovery()
        self.injury_system.heal_injuries()
        self.injury_system.reduce_suspensions()
        self.sponsor_system.pay_weekly_sponsorship(gs['player_team_id'])
        self.training_system.complete_trainings()

        # Paga stipendio allenatrice del giocatore
        self.coach_system.pay_weekly_salary(gs['player_team_id'])

        # Applica effetti pre-partita allenatrice (morale, fitness, ecc.)
        self.coach_system.apply_pregame_effects(gs['player_team_id'])

        self.db.advance_week()

        player_team = self.db.get_team(gs['player_team_id'])
        serie       = player_team.get('serie', 'A')

        # Trova prossima partita non giocata
        conn = self.db.connect()
        cur  = conn.cursor()
        cur.execute("""
            SELECT round, competition, serie
            FROM matches
            WHERE season=? AND played=0
              AND competition IN ('league','coppa_group','coppa_ko')
              AND (home_team_id=? OR away_team_id=?)
            ORDER BY
                CASE competition WHEN 'league' THEN 1 WHEN 'coppa_group' THEN 2 ELSE 3 END,
                round
            LIMIT 1
        """, (gs['current_season'], gs['player_team_id'], gs['player_team_id']))
        next_row = cur.fetchone()
        conn.close()

        if not next_row:
            return self._handle_season_end(gs)

        round_num   = next_row['round']
        competition = next_row['competition']
        match_serie = next_row['serie']

        # Raccoglie tutti i match di quel turno/competizione
        conn = self.db.connect()
        cur  = conn.cursor()
        if competition == 'league':
            cur.execute("""
                SELECT id FROM matches
                WHERE season=? AND round=? AND played=0
                  AND competition='league' AND serie=?
            """, (gs['current_season'], round_num, match_serie or serie))
        else:
            cur.execute("""
                SELECT id FROM matches
                WHERE season=? AND round=? AND played=0 AND competition=?
            """, (gs['current_season'], round_num, competition))
        match_ids = [r[0] for r in cur.fetchall()]
        conn.close()

        results = []
        for mid in match_ids:
            # Raccoglie modificatori allenatrice per ogni squadra coinvolta
            conn2 = self.db.connect()
            cur2  = conn2.cursor()
            cur2.execute("SELECT home_team_id, away_team_id FROM matches WHERE id=?", (mid,))
            m = cur2.fetchone()
            conn2.close()

            if m:
                home_mods = self.coach_system.get_match_modifiers(m['home_team_id'])
                away_mods = self.coach_system.get_match_modifiers(m['away_team_id'])
            else:
                home_mods = away_mods = {}

            # Passa i modificatori al match engine (vedi nota sotto)
            result = self.match_engine.play_match(mid, home_mods, away_mods)
            results.append(result)

        # Infortuni e cartellini per partita del giocatore
        player_result = None
        for r in results:
            if r['home_team'] == player_team['name'] or r['away_team'] == player_team['name']:
                player_result = r
                player_ids    = [p['id'] for p in self.db.get_team_players(gs['player_team_id'])][:11]
                self.injury_system.check_match_injuries(player_ids)
                if random.random() < 0.3:
                    self.injury_system.issue_card(
                        random.choice(player_ids),
                        'yellow' if random.random() < 0.9 else 'red'
                    )

        # Notizie risultati
        for r in results:
            comp_label = {
                'league':       f'Serie {serie}',
                'coppa_group':  'Coppa (Girone)',
                'coppa_ko':     'Coppa (KO)',
            }
            label = comp_label.get(competition, competition)
            self.db.add_news(
                f"{r['home_team']} {r['home_score']}-{r['away_score']} {r['away_team']}",
                f"{label} - Turno {round_num}",
                'match_result'
            )

        if competition == 'coppa_ko':
            self.coppa_manager.advance_coppa_ko(gs['current_season'])

        return {
            'round':        round_num,
            'competition':  competition,
            'all_results':  results,
            'player_result':player_result or (results[0] if results else None),
        }

    def _handle_season_end(self, gs: Dict) -> Dict:
        season = gs['current_season']

        coppa_winner = self.coppa_manager.get_coppa_winner(season)
        report       = self.league_manager.process_season_end(season)

        # Aggiorna statistiche stagionali delle allenatrici
        self.coach_system.end_of_season_update(season)

        self.db.add_news(
            f"Fine Stagione {season}!",
            f"Promosse: {', '.join([p['team'] + ' (' + p['from'] + '->' + p['to'] + ')' for p in report['promoted'][:3]])}. "
            f"Retrocesse: {', '.join([r['team'] for r in report['relegated'][:3]])}.",
            'season_end'
        )
        if coppa_winner:
            self.db.add_news(
                f"COPPA NAZIONALE: Vince {coppa_winner}!",
                f"{coppa_winner} conquista la Coppa Nazionale della stagione {season}!",
                'coppa_winner'
            )

        new_season = season + 1
        conn = self.db.connect()
        cur  = conn.cursor()
        cur.execute("UPDATE game_state SET current_season=?, current_round=1 WHERE id=1", (new_season,))
        cur.execute("UPDATE teams SET coppa_group=NULL")
        conn.commit()
        conn.close()

        self.league_manager.generate_all_leagues(new_season)
        self.coppa_manager.setup_coppa(new_season)

        player_team = self.db.get_team(gs['player_team_id'])
        new_serie   = self._get_player_serie(gs['player_team_id'])

        return {
            'round':        0,
            'competition':  'season_end',
            'season_ended': True,
            'old_season':   season,
            'new_season':   new_season,
            'player_result':{
                'home_team':    player_team['name'],
                'away_team':    'Fine Stagione',
                'home_score':   0,
                'away_score':   0,
                'events':       [],
                'season_report':report,
                'coppa_winner': coppa_winner,
                'new_serie':    new_serie,
            },
            'all_results': [],
        }

    # ── Recovery settimanale ─────────────────────────────────
    def _weekly_recovery(self):
        conn = self.db.connect()
        cur  = conn.cursor()
        cur.execute("SELECT id, fitness, morale FROM players")
        players = [dict(r) for r in cur.fetchall()]
        for p in players:
            new_fitness = min(100, p['fitness'] + random.randint(3, 8))
            new_morale  = min(100, max(20, p['morale'] + random.randint(-2, 3)))
            cur.execute(
                "UPDATE players SET fitness=?, morale=? WHERE id=?",
                (new_fitness, new_morale, p['id'])
            )
        conn.commit()
        conn.close()

    # ── Metodi esposti al frontend ───────────────────────────

    def get_standings_full(self) -> Dict:
        gs = self.db.get_game_state()
        return self.league_manager.get_all_standings(gs['current_season'])

    def get_player_serie_standings(self) -> List[Dict]:
        gs    = self.db.get_game_state()
        team  = self.db.get_team(gs['player_team_id'])
        serie = team.get('serie', 'A')
        return self.league_manager.get_serie_standings(serie, gs['current_season'])

    def get_coppa_status(self) -> Dict:
        gs      = self.db.get_game_state()
        season  = gs['current_season']
        bracket = self.coppa_manager.get_coppa_bracket(season)
        winner  = self.coppa_manager.get_coppa_winner(season)
        status  = self.coppa_manager.get_coppa_status(season)
        return {'bracket': bracket, 'winner': winner, 'status': status}

    def get_team_squad(self, team_id: int = None) -> List[Dict]:
        if team_id is None:
            gs      = self.db.get_game_state()
            team_id = gs['player_team_id']
        return self.db.get_team_players(team_id)

    def get_dashboard_data_full(self) -> Optional[Dict]:
        return self.get_dashboard_data()

    def execute_underground_operation(self, operation_type: str,
                                      target_info=None) -> Dict:
        gs = self.db.get_game_state()

        # Controlla se l'allenatrice modifica i costi underground
        mods = self.coach_system.get_match_modifiers(gs['player_team_id'])
        result = self.underground.execute_operation(
            operation_type, gs['player_team_id'], target_info
        )

        # Applica sconto underground se l'allenatrice ha l'abilità 'mob_connections'
        discount = mods.get('underground_cost_discount', 0.0)
        if discount > 0 and result.get('cost', 0) > 0:
            refund = result['cost'] * discount
            self.db.update_team_budget(gs['player_team_id'], refund, underground=True)
            result['discount_applied'] = refund
            result['message'] += f" (Sconto allenatrice: €{refund:,.0f} rimborsati)"

        return result

    def get_underground_menu(self) -> Dict:
        gs = self.db.get_game_state()
        return {
            'team':           self.db.get_team(gs['player_team_id']),
            'operations':     self.underground.get_available_operations(gs['player_team_id']),
            'mafia_contacts': self.underground.MAFIA_CONTACTS,
        }

    def transfer_player(self, player_id: int, new_team_id: int, transfer_fee: float) -> Dict:
        conn = self.db.connect()
        cur  = conn.cursor()
        cur.execute("SELECT * FROM players WHERE id=?", (player_id,))
        player      = dict(cur.fetchone())
        old_team_id = player['team_id']
        new_team    = self.db.get_team(new_team_id)
        if new_team['budget'] < transfer_fee:
            conn.close()
            return {'success': False, 'message': 'Budget insufficiente'}
        cur.execute("UPDATE players SET team_id=? WHERE id=?", (new_team_id, player_id))
        self.db.update_team_budget(new_team_id, -transfer_fee)
        self.db.update_team_budget(old_team_id, transfer_fee)
        conn.commit()
        conn.close()
        self.db.add_news(
            f"{player['name']} {player['surname']} trasferita!",
            f"Trasferimento per EUR{transfer_fee:,.0f}", 'transfer'
        )
        return {'success': True, 'message': f"{player['name']} {player['surname']} trasferita!"}

    def save_game(self, save_name: str = "autosave") -> Dict:
        return {'success': True, 'message': f'Partita salvata: {save_name}'}

    def get_match_details(self, match_id: int) -> Dict:
        conn = self.db.connect()
        cur  = conn.cursor()
        cur.execute("""
            SELECT m.*, ht.name as home_name, at.name as away_name
            FROM matches m
            JOIN teams ht ON m.home_team_id=ht.id
            JOIN teams at ON m.away_team_id=at.id
            WHERE m.id=?
        """, (match_id,))
        match = dict(cur.fetchone())
        conn.close()
        return match

    # ── Metodi esposti per le allenatrici ────────────────────

    def get_my_coach(self) -> Optional[Dict]:
        """Restituisce la scheda completa dell'allenatrice del giocatore."""
        gs = self.db.get_game_state()
        return self.coach_system.get_team_coach(gs['player_team_id'])

    def get_coaches_market(self) -> List[Dict]:
        """Elenco allenatrici disponibili sul mercato."""
        return self.coach_system.get_market_coaches(limit=30)

    def hire_coach(self, coach_id: int) -> Dict:
        """Ingaggia un'allenatrice per la squadra del giocatore."""
        gs = self.db.get_game_state()
        return self.coach_system.hire_coach(coach_id, gs['player_team_id'])

    def fire_coach(self) -> Dict:
        """Licenzia l'allenatrice attuale del giocatore."""
        gs = self.db.get_game_state()
        return self.coach_system.fire_coach(gs['player_team_id'])

    def get_coaches_ranking(self) -> List[Dict]:
        """Classifica globale delle allenatrici."""
        gs = self.db.get_game_state()
        return self.coach_system.get_coaches_ranking(gs['current_season'])

    def get_coach_profile(self, coach_id: int) -> Optional[Dict]:
        """Scheda completa di una singola allenatrice."""
        return self.coach_system.get_coach(coach_id)
