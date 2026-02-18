"""
DONNA FC: Underground Manager - Player Profile System
Sistema schede dettagliate giocatrici con storia e progressione
"""

from typing import Dict, List, Optional
import random
from datetime import datetime, timedelta

class PlayerProfileSystem:
    
    PERSONALITY_TRAITS = [
        'Leadersip naturale', 'Carattere forte', 'Timida', 'Estroversa',
        'Ambiziosa', 'Rilassata', 'Competitiva', 'Cooperativa',
        'Disciplinata', 'Ribelle', 'Professionale', 'Casinista'
    ]
    
    PREFERRED_FOOT = ['Destro', 'Sinistro', 'Ambidestro']
    
    INJURY_PRONE = ['Molto fragile', 'Fragile', 'Normale', 'Resistente', 'Iron Woman']
    
    def __init__(self, db_manager):
        self.db = db_manager
        self._initialize_profile_tables()
    
    def _initialize_profile_tables(self):
        """Crea tabelle profili"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS player_profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                player_id INTEGER UNIQUE,
                preferred_foot TEXT,
                personality TEXT,
                injury_proneness TEXT,
                contract_expiry TEXT,
                previous_clubs TEXT,
                career_goals INTEGER DEFAULT 0,
                career_assists INTEGER DEFAULT 0,
                career_appearances INTEGER DEFAULT 0,
                best_season TEXT,
                FOREIGN KEY (player_id) REFERENCES players(id)
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS player_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                player_id INTEGER,
                season INTEGER,
                team_name TEXT,
                goals INTEGER DEFAULT 0,
                assists INTEGER DEFAULT 0,
                appearances INTEGER DEFAULT 0,
                FOREIGN KEY (player_id) REFERENCES players(id)
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS player_achievements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                player_id INTEGER,
                achievement_type TEXT,
                achievement_name TEXT,
                season INTEGER,
                date_achieved TEXT,
                FOREIGN KEY (player_id) REFERENCES players(id)
            )
        """)
        
        conn.commit()
        conn.close()
    
    def create_profile(self, player_id: int) -> Dict:
        """Crea profilo per giocatrice"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM players WHERE id = ?", (player_id,))
        player = dict(cursor.fetchone())
        
        # Genera attributi profilo
        preferred_foot = random.choice(self.PREFERRED_FOOT)
        personality = random.choice(self.PERSONALITY_TRAITS)
        
        # Injury proneness basato su physical
        if player['physical'] > 80:
            injury_proneness = random.choice(['Resistente', 'Iron Woman'])
        elif player['physical'] > 70:
            injury_proneness = 'Normale'
        elif player['physical'] > 60:
            injury_proneness = 'Fragile'
        else:
            injury_proneness = random.choice(['Fragile', 'Molto fragile'])
        
        # Contratto (2-5 anni)
        years = random.randint(2, 5)
        contract_expiry = (datetime.now() + timedelta(days=365*years)).strftime('%Y-%m-%d')
        
        # Previous clubs (simula carriera)
        previous_clubs = self._generate_previous_clubs(player['age'])
        
        # Career stats (simula)
        career_apps = random.randint(50, 300) if player['age'] > 23 else random.randint(10, 80)
        career_goals = int(career_apps * random.uniform(0.1, 0.4)) if player['position'] in ['ST', 'LW', 'RW'] else int(career_apps * random.uniform(0.02, 0.15))
        career_assists = int(career_apps * random.uniform(0.05, 0.25))
        
        cursor.execute("""
            INSERT OR REPLACE INTO player_profiles (
                player_id, preferred_foot, personality, injury_proneness,
                contract_expiry, previous_clubs, career_goals, career_assists,
                career_appearances
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (player_id, preferred_foot, personality, injury_proneness,
              contract_expiry, previous_clubs, career_goals, career_assists,
              career_apps))
        
        conn.commit()
        conn.close()
        
        return self.get_full_profile(player_id)
    
    def _generate_previous_clubs(self, age: int) -> str:
        """Genera lista club precedenti"""
        clubs = [
            'Primavera Roma', 'Giovanili Inter', 'Settore giovanile Juve',
            'AS Roma Femminile', 'Milan Ladies', 'Fiorentina Youth',
            'Torino FC', 'Napoli Women', 'Bologna Calcio', 'Atalanta Bergamo'
        ]
        
        num_clubs = 0
        if age < 20:
            num_clubs = random.randint(0, 1)
        elif age < 25:
            num_clubs = random.randint(1, 2)
        elif age < 30:
            num_clubs = random.randint(2, 4)
        else:
            num_clubs = random.randint(3, 6)
        
        if num_clubs == 0:
            return 'Nessuno (prima squadra)'
        
        selected = random.sample(clubs, min(num_clubs, len(clubs)))
        return ', '.join(selected)
    
    def get_full_profile(self, player_id: int) -> Dict:
        """Recupera profilo completo"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        # Player + Profile
        cursor.execute("""
            SELECT p.*, pr.*, t.name as team_name
            FROM players p
            LEFT JOIN player_profiles pr ON p.id = pr.player_id
            LEFT JOIN teams t ON p.team_id = t.id
            WHERE p.id = ?
        """, (player_id,))
        
        row = cursor.fetchone()
        if not row:
            conn.close()
            return None
        
        profile = dict(row)
        
        # Se non ha profilo, crealo
        if not profile.get('preferred_foot'):
            conn.close()
            return self.create_profile(player_id)
        
        # Stats stagionali
        game_state = self.db.get_game_state()
        season = game_state['current_season'] if game_state else 1
        
        cursor.execute("""
            SELECT * FROM player_stats 
            WHERE player_id = ? AND season = ?
        """, (player_id, season))
        
        stats_row = cursor.fetchone()
        if stats_row:
            profile['season_stats'] = dict(stats_row)
        else:
            profile['season_stats'] = {
                'goals': 0, 'assists': 0, 'appearances': 0,
                'yellow_cards': 0, 'red_cards': 0
            }
        
        # History
        cursor.execute("""
            SELECT * FROM player_history 
            WHERE player_id = ?
            ORDER BY season DESC
            LIMIT 5
        """, (player_id,))
        
        profile['history'] = [dict(row) for row in cursor.fetchall()]
        
        # Achievements
        cursor.execute("""
            SELECT * FROM player_achievements 
            WHERE player_id = ?
            ORDER BY season DESC
        """, (player_id,))
        
        profile['achievements'] = [dict(row) for row in cursor.fetchall()]
        
        # Calcola tendenza (miglioramento/peggioramento)
        profile['trend'] = self._calculate_trend(player_id)
        
        # Valore di mercato stimato
        profile['market_value_trend'] = self._estimate_value_trend(profile)
        
        conn.close()
        return profile
    
    def _calculate_trend(self, player_id: int) -> str:
        """Calcola tendenza performance"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT season, goals + assists as contributions
            FROM player_stats
            WHERE player_id = ?
            ORDER BY season DESC
            LIMIT 2
        """, (player_id,))
        
        seasons = cursor.fetchall()
        conn.close()
        
        if len(seasons) < 2:
            return 'Stabile'
        
        current = seasons[0]['contributions'] or 0
        previous = seasons[1]['contributions'] or 0
        
        if current > previous * 1.2:
            return ' In crescita'
        elif current < previous * 0.8:
            return ' In calo'
        else:
            return ' Stabile'
    
    def _estimate_value_trend(self, profile: Dict) -> str:
        """Stima andamento valore"""
        age = profile['age']
        overall = profile['overall']
        
        if age < 23 and overall > 70:
            return ' Valore in aumento'
        elif age > 30:
            return ' Valore in calo'
        elif profile['season_stats']['goals'] > 10:
            return ' Hot property'
        else:
            return ' Stabile'
    
    def add_achievement(self, player_id: int, achievement_type: str, 
                       achievement_name: str, season: int):
        """Aggiungi achievement"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO player_achievements (
                player_id, achievement_type, achievement_name, season, date_achieved
            ) VALUES (?, ?, ?, ?, ?)
        """, (player_id, achievement_type, achievement_name, season, 
              datetime.now().strftime('%Y-%m-%d')))
        
        conn.commit()
        conn.close()
    
    def update_season_history(self, player_id: int, season: int):
        """Aggiorna storico stagionale"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        # Get season stats
        cursor.execute("""
            SELECT ps.*, p.team_id, t.name as team_name
            FROM player_stats ps
            JOIN players p ON ps.player_id = p.id
            JOIN teams t ON p.team_id = t.id
            WHERE ps.player_id = ? AND ps.season = ?
        """, (player_id, season))
        
        stats = cursor.fetchone()
        
        if stats:
            cursor.execute("""
                INSERT INTO player_history (
                    player_id, season, team_name, goals, assists, appearances
                ) VALUES (?, ?, ?, ?, ?, ?)
            """, (player_id, season, stats['team_name'],
                  stats.get('goals', 0), stats.get('assists', 0),
                  stats.get('appearances', 0)))
            
            conn.commit()
        
        conn.close()
    
    def get_player_comparison_card(self, player1_id: int, player2_id: int) -> Dict:
        """Confronto visivo tra due giocatrici"""
        profile1 = self.get_full_profile(player1_id)
        profile2 = self.get_full_profile(player2_id)
        
        if not profile1 or not profile2:
            return None
        
        return {
            'player1': {
                'name': f"{profile1['name']} {profile1['surname']}",
                'overall': profile1['overall'],
                'age': profile1['age'],
                'value': profile1['value'],
                'attributes': {
                    'PAC': profile1['pace'],
                    'SHO': profile1['shooting'],
                    'PAS': profile1['passing'],
                    'DRI': profile1['dribbling'],
                    'DEF': profile1['defending'],
                    'PHY': profile1['physical']
                },
                'season_goals': profile1['season_stats']['goals'],
                'season_assists': profile1['season_stats']['assists']
            },
            'player2': {
                'name': f"{profile2['name']} {profile2['surname']}",
                'overall': profile2['overall'],
                'age': profile2['age'],
                'value': profile2['value'],
                'attributes': {
                    'PAC': profile2['pace'],
                    'SHO': profile2['shooting'],
                    'PAS': profile2['passing'],
                    'DRI': profile2['dribbling'],
                    'DEF': profile2['defending'],
                    'PHY': profile2['physical']
                },
                'season_goals': profile2['season_stats']['goals'],
                'season_assists': profile2['season_stats']['assists']
            }
        }
