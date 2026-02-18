"""
DONNA FC: Underground Manager - Statistics System
Sistema statistiche avanzate e classifiche
"""

from typing import Dict, List, Optional
import json

class StatisticsSystem:
    
    def __init__(self, db_manager):
        self.db = db_manager
        self._initialize_stats_tables()
    
    def _initialize_stats_tables(self):
        """Crea tabelle statistiche"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        # Tabella statistiche giocatrici
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS player_stats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                player_id INTEGER,
                season INTEGER,
                appearances INTEGER DEFAULT 0,
                goals INTEGER DEFAULT 0,
                assists INTEGER DEFAULT 0,
                yellow_cards INTEGER DEFAULT 0,
                red_cards INTEGER DEFAULT 0,
                minutes_played INTEGER DEFAULT 0,
                shots INTEGER DEFAULT 0,
                shots_on_target INTEGER DEFAULT 0,
                passes_completed INTEGER DEFAULT 0,
                tackles INTEGER DEFAULT 0,
                interceptions INTEGER DEFAULT 0,
                clean_sheets INTEGER DEFAULT 0,
                FOREIGN KEY (player_id) REFERENCES players(id),
                UNIQUE(player_id, season)
            )
        """)
        
        # Tabella statistiche squadre
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS team_stats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                team_id INTEGER,
                season INTEGER,
                goals_scored INTEGER DEFAULT 0,
                goals_conceded INTEGER DEFAULT 0,
                shots INTEGER DEFAULT 0,
                shots_on_target INTEGER DEFAULT 0,
                possession_avg REAL DEFAULT 50.0,
                pass_accuracy REAL DEFAULT 75.0,
                clean_sheets INTEGER DEFAULT 0,
                FOREIGN KEY (team_id) REFERENCES teams(id),
                UNIQUE(team_id, season)
            )
        """)
        
        conn.commit()
        conn.close()
    
    def record_goal(self, player_id: int, season: int, assists: Optional[int] = None):
        """Registra gol"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO player_stats (player_id, season, goals, appearances)
            VALUES (?, ?, 1, 1)
            ON CONFLICT(player_id, season) DO UPDATE SET
                goals = goals + 1
        """, (player_id, season))
        
        if assists:
            cursor.execute("""
                INSERT INTO player_stats (player_id, season, assists, appearances)
                VALUES (?, ?, 1, 1)
                ON CONFLICT(player_id, season) DO UPDATE SET
                    assists = assists + 1
            """, (assists, season))
        
        conn.commit()
        conn.close()
    
    def record_match_stats(self, player_id: int, season: int, stats: Dict):
        """Registra statistiche partita"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO player_stats (
                player_id, season, appearances, minutes_played,
                goals, assists, shots, shots_on_target,
                passes_completed, tackles, interceptions
            ) VALUES (?, ?, 1, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(player_id, season) DO UPDATE SET
                appearances = appearances + 1,
                minutes_played = minutes_played + ?,
                goals = goals + ?,
                assists = assists + ?,
                shots = shots + ?,
                shots_on_target = shots_on_target + ?,
                passes_completed = passes_completed + ?,
                tackles = tackles + ?,
                interceptions = interceptions + ?
        """, (
            player_id, season, 
            stats.get('minutes', 90),
            stats.get('goals', 0),
            stats.get('assists', 0),
            stats.get('shots', 0),
            stats.get('shots_on_target', 0),
            stats.get('passes', 0),
            stats.get('tackles', 0),
            stats.get('interceptions', 0),
            # Repeat for UPDATE
            stats.get('minutes', 90),
            stats.get('goals', 0),
            stats.get('assists', 0),
            stats.get('shots', 0),
            stats.get('shots_on_target', 0),
            stats.get('passes', 0),
            stats.get('tackles', 0),
            stats.get('interceptions', 0)
        ))
        
        conn.commit()
        conn.close()
    
    def get_top_scorers(self, season: int, limit: int = 10) -> List[Dict]:
        """Classifica marcatrici"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT 
                ps.goals,
                ps.appearances,
                p.name,
                p.surname,
                p.position,
                t.name as team_name
            FROM player_stats ps
            JOIN players p ON ps.player_id = p.id
            JOIN teams t ON p.team_id = t.id
            WHERE ps.season = ? AND ps.goals > 0
            ORDER BY ps.goals DESC, ps.appearances ASC
            LIMIT ?
        """, (season, limit))
        
        scorers = []
        for i, row in enumerate(cursor.fetchall(), 1):
            scorer = dict(row)
            scorer['rank'] = i
            scorer['goals_per_game'] = round(scorer['goals'] / max(scorer['appearances'], 1), 2)
            scorers.append(scorer)
        
        conn.close()
        return scorers
    
    def get_top_assisters(self, season: int, limit: int = 10) -> List[Dict]:
        """Classifica assist-woman"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT 
                ps.assists,
                ps.appearances,
                p.name,
                p.surname,
                p.position,
                t.name as team_name
            FROM player_stats ps
            JOIN players p ON ps.player_id = p.id
            JOIN teams t ON p.team_id = t.id
            WHERE ps.season = ? AND ps.assists > 0
            ORDER BY ps.assists DESC, ps.appearances ASC
            LIMIT ?
        """, (season, limit))
        
        assisters = []
        for i, row in enumerate(cursor.fetchall(), 1):
            assister = dict(row)
            assister['rank'] = i
            assisters.append(assister)
        
        conn.close()
        return assisters
    
    def get_disciplinary_record(self, season: int, limit: int = 10) -> List[Dict]:
        """Classifica cartellini"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT 
                ps.yellow_cards,
                ps.red_cards,
                (ps.yellow_cards + ps.red_cards * 3) as total_points,
                p.name,
                p.surname,
                p.position,
                t.name as team_name
            FROM player_stats ps
            JOIN players p ON ps.player_id = p.id
            JOIN teams t ON p.team_id = t.id
            WHERE ps.season = ?
            ORDER BY total_points DESC
            LIMIT ?
        """, (season, limit))
        
        records = []
        for i, row in enumerate(cursor.fetchall(), 1):
            record = dict(row)
            record['rank'] = i
            records.append(record)
        
        conn.close()
        return records
    
    def get_player_full_stats(self, player_id: int, season: int) -> Dict:
        """Statistiche complete giocatrice"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        # Stats di base
        cursor.execute("""
            SELECT p.*, ps.*, t.name as team_name
            FROM players p
            LEFT JOIN player_stats ps ON p.id = ps.player_id AND ps.season = ?
            LEFT JOIN teams t ON p.team_id = t.id
            WHERE p.id = ?
        """, (season, player_id))
        
        row = cursor.fetchone()
        if not row:
            conn.close()
            return None
        
        stats = dict(row)
        
        # Calcola medie
        if stats.get('appearances', 0) > 0:
            stats['goals_per_game'] = round(stats.get('goals', 0) / stats['appearances'], 2)
            stats['assists_per_game'] = round(stats.get('assists', 0) / stats['appearances'], 2)
            stats['minutes_per_game'] = round(stats.get('minutes_played', 0) / stats['appearances'], 1)
        else:
            stats['goals_per_game'] = 0
            stats['assists_per_game'] = 0
            stats['minutes_per_game'] = 0
        
        # Shot accuracy
        if stats.get('shots', 0) > 0:
            stats['shot_accuracy'] = round(
                (stats.get('shots_on_target', 0) / stats['shots']) * 100, 1
            )
        else:
            stats['shot_accuracy'] = 0
        
        conn.close()
        return stats
    
    def get_team_statistics(self, team_id: int, season: int) -> Dict:
        """Statistiche squadra"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        # Goals scored/conceded from matches
        cursor.execute("""
            SELECT 
                SUM(CASE 
                    WHEN m.home_team_id = ? THEN m.home_score 
                    WHEN m.away_team_id = ? THEN m.away_score 
                    ELSE 0 END) as goals_scored,
                SUM(CASE 
                    WHEN m.home_team_id = ? THEN m.away_score 
                    WHEN m.away_team_id = ? THEN m.home_score 
                    ELSE 0 END) as goals_conceded,
                COUNT(CASE 
                    WHEN (m.home_team_id = ? AND m.away_score = 0) OR
                         (m.away_team_id = ? AND m.home_score = 0)
                    THEN 1 END) as clean_sheets
            FROM matches m
            WHERE (m.home_team_id = ? OR m.away_team_id = ?)
              AND m.played = 1
              AND m.season = ?
        """, (team_id, team_id, team_id, team_id, team_id, team_id, team_id, team_id, season))
        
        stats = dict(cursor.fetchone())
        
        # Top scorer
        cursor.execute("""
            SELECT p.name, p.surname, ps.goals
            FROM player_stats ps
            JOIN players p ON ps.player_id = p.id
            WHERE p.team_id = ? AND ps.season = ?
            ORDER BY ps.goals DESC
            LIMIT 1
        """, (team_id, season))
        
        top_scorer = cursor.fetchone()
        if top_scorer:
            stats['top_scorer'] = dict(top_scorer)
        
        # Most appearances
        cursor.execute("""
            SELECT p.name, p.surname, ps.appearances
            FROM player_stats ps
            JOIN players p ON ps.player_id = p.id
            WHERE p.team_id = ? AND ps.season = ?
            ORDER BY ps.appearances DESC
            LIMIT 1
        """, (team_id, season))
        
        most_games = cursor.fetchone()
        if most_games:
            stats['most_appearances'] = dict(most_games)
        
        conn.close()
        return stats
    
    def get_league_leaders(self, season: int) -> Dict:
        """Leaders di categoria"""
        return {
            'top_scorers': self.get_top_scorers(season, 5),
            'top_assisters': self.get_top_assisters(season, 5),
            'most_cards': self.get_disciplinary_record(season, 5)
        }
    
    def get_player_comparison(self, player1_id: int, player2_id: int, season: int) -> Dict:
        """Confronta due giocatrici"""
        player1 = self.get_player_full_stats(player1_id, season)
        player2 = self.get_player_full_stats(player2_id, season)
        
        if not player1 or not player2:
            return None
        
        comparison = {
            'player1': player1,
            'player2': player2,
            'comparison': {}
        }
        
        # Compare key stats
        stats_to_compare = ['goals', 'assists', 'overall', 'pace', 'shooting', 
                           'passing', 'dribbling', 'defending', 'physical']
        
        for stat in stats_to_compare:
            val1 = player1.get(stat, 0) or 0
            val2 = player2.get(stat, 0) or 0
            
            comparison['comparison'][stat] = {
                'player1': val1,
                'player2': val2,
                'difference': val1 - val2,
                'winner': 1 if val1 > val2 else (2 if val2 > val1 else 0)
            }
        
        return comparison
    
    def get_season_summary(self, season: int) -> Dict:
        """Riassunto stagionale"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        # Total goals
        cursor.execute("""
            SELECT SUM(home_score + away_score) as total_goals
            FROM matches WHERE season = ? AND played = 1
        """, (season,))
        total_goals = cursor.fetchone()['total_goals'] or 0
        
        # Highest scoring match
        cursor.execute("""
            SELECT 
                home_score + away_score as total,
                home_score,
                away_score,
                ht.name as home_team,
                at.name as away_team
            FROM matches m
            JOIN teams ht ON m.home_team_id = ht.id
            JOIN teams at ON m.away_team_id = at.id
            WHERE m.season = ? AND m.played = 1
            ORDER BY total DESC
            LIMIT 1
        """, (season,))
        
        highest_scoring = cursor.fetchone()
        
        conn.close()
        
        return {
            'season': season,
            'total_goals': total_goals,
            'highest_scoring_match': dict(highest_scoring) if highest_scoring else None,
            'leaders': self.get_league_leaders(season)
        }
