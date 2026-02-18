"""
DONNA FC: Underground Manager - Database Manager
Gestione database SQLite per il gioco
"""

import sqlite3
import json
from datetime import datetime
from typing import List, Dict, Optional, Tuple
import random

class DatabaseManager:
    def __init__(self, db_path: str = "donna_fc.db"):
        self.db_path = db_path
        self.conn = None
        self.initialize_database()
    
    def connect(self):
        """Crea connessione al database"""
        conn = sqlite3.connect(self.db_path, timeout=10)
        conn.row_factory = sqlite3.Row
        return conn
    
    def close(self):
        """Chiude connessione"""
        if self.conn:
            self.conn.close()
    
    def initialize_database(self):
        """Crea le tabelle del database"""
        conn = self.connect()
        cursor = conn.cursor()
        
        # Tabella squadre
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS teams (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                city TEXT,
                budget REAL DEFAULT 1000000,
                underground_budget REAL DEFAULT 0,
                reputation INTEGER DEFAULT 50,
                is_player_team BOOLEAN DEFAULT 0,
                serie TEXT DEFAULT 'A',
                coppa_group TEXT DEFAULT NULL
            )
        """)
        
        # Tabella giocatrici
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS players (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                surname TEXT NOT NULL,
                age INTEGER,
                nationality TEXT,
                position TEXT,
                overall INTEGER,
                pace INTEGER,
                shooting INTEGER,
                passing INTEGER,
                dribbling INTEGER,
                defending INTEGER,
                physical INTEGER,
                value REAL,
                wage REAL,
                team_id INTEGER,
                morale INTEGER DEFAULT 75,
                fitness INTEGER DEFAULT 100,
                loyalty INTEGER DEFAULT 50,
                is_corrupted BOOLEAN DEFAULT 0,
                FOREIGN KEY (team_id) REFERENCES teams(id)
            )
        """)
        
        # Tabella partite
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS matches (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                season INTEGER,
                round INTEGER,
                home_team_id INTEGER,
                away_team_id INTEGER,
                home_score INTEGER DEFAULT 0,
                away_score INTEGER DEFAULT 0,
                played BOOLEAN DEFAULT 0,
                match_events TEXT,
                competition TEXT DEFAULT 'league',
                serie TEXT DEFAULT NULL,
                coppa_group TEXT DEFAULT NULL,
                coppa_leg TEXT DEFAULT NULL,  -- 'andata' o 'ritorno' per le gare di coppa
                FOREIGN KEY (home_team_id) REFERENCES teams(id),
                FOREIGN KEY (away_team_id) REFERENCES teams(id)
            )
        """)
        
        # Tabella stagione
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS game_state (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                current_season INTEGER DEFAULT 1,
                current_round INTEGER DEFAULT 1,
                player_team_id INTEGER,
                total_weeks INTEGER DEFAULT 0,
                FOREIGN KEY (player_team_id) REFERENCES teams(id)
            )
        """)
        
        # Tabella operazioni underground
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS underground_operations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT,
                target_id INTEGER,
                cost REAL,
                success_rate REAL,
                executed_week INTEGER,
                result TEXT
            )
        """)
        
        # Tabella news/eventi
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS news (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                week INTEGER,
                title TEXT,
                content TEXT,
                type TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Tabella allenamenti
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS training_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                player_id INTEGER,
                training_type TEXT,
                start_week INTEGER,
                duration INTEGER,
                completed BOOLEAN DEFAULT 0,
                FOREIGN KEY (player_id) REFERENCES players(id)
            )
        """)

        # Tabella tattiche
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS team_tactics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                team_id INTEGER UNIQUE,
                formation TEXT DEFAULT '4-4-2',
                mentality TEXT DEFAULT 'balanced',
                FOREIGN KEY (team_id) REFERENCES teams(id)
            )
        """)

        # Tabella sponsor
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS team_sponsors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                team_id INTEGER,
                sponsor_name TEXT,
                sponsor_type TEXT,
                payment_per_week REAL,
                signed_week INTEGER,
                active BOOLEAN DEFAULT 1,
                FOREIGN KEY (team_id) REFERENCES teams(id)
            )
        """)

        # Tabella infortuni
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS injuries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                player_id INTEGER,
                injury_type TEXT,
                injury_name TEXT,
                duration_weeks INTEGER,
                remaining_weeks INTEGER,
                occurred_week INTEGER,
                FOREIGN KEY (player_id) REFERENCES players(id)
            )
        """)
        
        conn.commit()
        conn.close()
    
    def create_team(self, name: str, city: str, budget: float = 1000000,
                    is_player: bool = False, serie: str = 'A') -> int:
        """Crea una nuova squadra"""
        conn = self.connect()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO teams (name, city, budget, is_player_team, serie)
            VALUES (?, ?, ?, ?, ?)
        """, (name, city, budget, is_player, serie))
        team_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return team_id
    
    def create_player(self, player_data: Dict) -> int:
        """Crea una nuova giocatrice"""
        conn = self.connect()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO players (
                name, surname, age, nationality, position,
                overall, pace, shooting, passing, dribbling, defending, physical,
                value, wage, team_id, morale, fitness
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            player_data['name'], player_data['surname'], player_data['age'],
            player_data['nationality'], player_data['position'],
            player_data['overall'], player_data['pace'], player_data['shooting'],
            player_data['passing'], player_data['dribbling'], player_data['defending'],
            player_data['physical'], player_data['value'], player_data['wage'],
            player_data.get('team_id'), player_data.get('morale', 75),
            player_data.get('fitness', 100)
        ))
        
        player_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return player_id
    
    def get_team(self, team_id: int) -> Optional[Dict]:
        """Recupera dati squadra"""
        conn = self.connect()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM teams WHERE id = ?", (team_id,))
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return dict(row)
        return None
    
    def get_team_players(self, team_id: int) -> List[Dict]:
        """Recupera giocatrici di una squadra"""
        conn = self.connect()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM players WHERE team_id = ?
            ORDER BY overall DESC
        """, (team_id,))
        
        players = [dict(row) for row in cursor.fetchall()]
        conn.close()
        
        return players
    
    def get_all_teams(self) -> List[Dict]:
        """Recupera tutte le squadre"""
        conn = self.connect()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM teams ORDER BY name")
        teams = [dict(row) for row in cursor.fetchall()]
        conn.close()
        
        return teams
    
    def update_team_budget(self, team_id: int, amount: float, underground: bool = False):
        """Aggiorna budget squadra"""
        conn = self.connect()
        cursor = conn.cursor()
        
        field = "underground_budget" if underground else "budget"
        cursor.execute(f"""
            UPDATE teams SET {field} = {field} + ?
            WHERE id = ?
        """, (amount, team_id))
        
        conn.commit()
        conn.close()
    
    def create_match(self, season: int, round_num: int, 
                    home_id: int, away_id: int) -> int:
        """Crea una partita"""
        conn = self.connect()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO matches (season, round, home_team_id, away_team_id)
            VALUES (?, ?, ?, ?)
        """, (season, round_num, home_id, away_id))
        
        match_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return match_id
    
    def update_match_result(self, match_id: int, home_score: int, 
                           away_score: int, events: str):
        """Aggiorna risultato partita"""
        conn = self.connect()
        cursor = conn.cursor()
        
        cursor.execute("""
            UPDATE matches 
            SET home_score = ?, away_score = ?, played = 1, match_events = ?
            WHERE id = ?
        """, (home_score, away_score, events, match_id))
        
        conn.commit()
        conn.close()
    
    def get_standings(self, season: int, serie: str = None) -> List[Dict]:
        """Calcola classifica (opzionalmente filtrata per serie)"""
        # Deleghiamo a LeagueManager se disponibile, altrimenti query base
        conn = self.connect()
        cursor = conn.cursor()
        if serie:
            cursor.execute("SELECT * FROM teams WHERE serie = ?", (serie,))
        else:
            cursor.execute("SELECT * FROM teams")
        teams = [dict(r) for r in cursor.fetchall()]
        standings = []
        for t in teams:
            tid = t['id']
            comp_filter = "AND m.competition = 'league'" if serie else "AND (m.competition = 'league' OR m.competition IS NULL)"
            cursor.execute(f"""
                SELECT
                    COUNT(CASE WHEN m.played=1 THEN 1 END) as played,
                    COUNT(CASE WHEN m.played=1 AND (
                        (m.home_team_id=? AND m.home_score>m.away_score) OR
                        (m.away_team_id=? AND m.away_score>m.home_score)) THEN 1 END) as wins,
                    COUNT(CASE WHEN m.played=1 AND m.home_score=m.away_score THEN 1 END) as draws,
                    COUNT(CASE WHEN m.played=1 AND (
                        (m.home_team_id=? AND m.home_score<m.away_score) OR
                        (m.away_team_id=? AND m.away_score<m.home_score)) THEN 1 END) as losses,
                    SUM(CASE WHEN m.home_team_id=? THEN m.home_score WHEN m.away_team_id=? THEN m.away_score ELSE 0 END) as gf,
                    SUM(CASE WHEN m.home_team_id=? THEN m.away_score WHEN m.away_team_id=? THEN m.home_score ELSE 0 END) as ga
                FROM matches m
                WHERE m.season=? {comp_filter}
                  AND (m.home_team_id=? OR m.away_team_id=?)
            """, (tid,tid,tid,tid,tid,tid,tid,tid, season, tid,tid))
            row = dict(cursor.fetchone())
            gf = row['gf'] or 0
            ga = row['ga'] or 0
            standings.append({
                'id': t['id'], 'name': t['name'],
                'serie': t.get('serie','A'),
                'is_player_team': bool(t.get('is_player_team', 0)),
                'played': row['played'] or 0,
                'wins': row['wins'] or 0, 'draws': row['draws'] or 0, 'losses': row['losses'] or 0,
                'goals_for': gf, 'goals_against': ga,
                'goal_diff': gf - ga,
                'points': (row['wins'] or 0)*3 + (row['draws'] or 0)
            })
        conn.close()
        standings.sort(key=lambda x: (x['points'], x['goal_diff'], x['goals_for']), reverse=True)
        return standings
    
    def initialize_game_state(self, player_team_id: int):
        """Inizializza stato di gioco"""
        conn = self.connect()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT OR REPLACE INTO game_state (id, player_team_id)
            VALUES (1, ?)
        """, (player_team_id,))
        
        conn.commit()
        conn.close()
    
    def get_game_state(self) -> Dict:
        """Recupera stato di gioco"""
        conn = self.connect()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM game_state WHERE id = 1")
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return dict(row)
        return None
    
    def advance_week(self):
        """Avanza di una settimana"""
        conn = self.connect()
        cursor = conn.cursor()
        
        cursor.execute("""
            UPDATE game_state 
            SET total_weeks = total_weeks + 1,
                current_round = current_round + 1
            WHERE id = 1
        """)
        
        conn.commit()
        conn.close()
    
    def add_news(self, title: str, content: str, news_type: str = "general"):
        """Aggiunge notizia"""
        conn = self.connect()
        cursor = conn.cursor()
        
        game_state = self.get_game_state()
        week = game_state['total_weeks'] if game_state else 0
        
        cursor.execute("""
            INSERT INTO news (week, title, content, type)
            VALUES (?, ?, ?, ?)
        """, (week, title, content, news_type))
        
        conn.commit()
        conn.close()
    
    def get_recent_news(self, limit: int = 10) -> List[Dict]:
        """Recupera notizie recenti"""
        conn = self.connect()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM news 
            ORDER BY id DESC 
            LIMIT ?
        """, (limit,))
        
        news = [dict(row) for row in cursor.fetchall()]
        conn.close()
        
        return news
