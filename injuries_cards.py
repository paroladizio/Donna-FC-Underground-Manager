"""
DONNA FC: Underground Manager - Injuries & Cards System
Sistema infortuni e squalifiche
"""

import random
from typing import Dict, List
from datetime import datetime, timedelta

class InjuryCardsSystem:
    
    INJURY_TYPES = {
        'minor': {
            'names': ['Contusione', 'Affaticamento muscolare', 'Crampi'],
            'duration_range': (1, 2),
            'probability': 0.60
        },
        'moderate': {
            'names': ['Stiramento', 'Distorsione caviglia', 'Contrattura'],
            'duration_range': (2, 4),
            'probability': 0.30
        },
        'severe': {
            'names': ['Rottura legamento', 'Frattura', 'Lesione muscolare grave'],
            'duration_range': (6, 12),
            'probability': 0.10
        }
    }
    
    def __init__(self, db_manager):
        self.db = db_manager
    
    def check_match_injuries(self, player_ids: List[int]) -> List[Dict]:
        """Controlla infortuni durante partita"""
        injuries = []
        
        for player_id in player_ids:
            # Probabilit base infortunio: 3% per giocatrice
            if random.random() < 0.03:
                injury = self._generate_injury(player_id)
                injuries.append(injury)
        
        return injuries
    
    def _generate_injury(self, player_id: int) -> Dict:
        """Genera un infortunio casuale"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM players WHERE id = ?", (player_id,))
        player = dict(cursor.fetchone())
        
        # Scegli tipo infortunio
        rand = random.random()
        if rand < 0.60:
            injury_type = 'minor'
        elif rand < 0.90:
            injury_type = 'moderate'
        else:
            injury_type = 'severe'
        
        injury_info = self.INJURY_TYPES[injury_type]
        injury_name = random.choice(injury_info['names'])
        duration = random.randint(*injury_info['duration_range'])
        
        # Registra infortunio
        cursor.execute("""
            UPDATE players 
            SET fitness = 0
            WHERE id = ?
        """, (player_id,))
        
        # Aggiungi alla tabella infortuni (se esiste)
        try:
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
            
            game_state = self.db.get_game_state()
            current_week = game_state['total_weeks'] if game_state else 0
            
            cursor.execute("""
                INSERT INTO injuries (player_id, injury_type, injury_name, 
                                     duration_weeks, remaining_weeks, occurred_week)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (player_id, injury_type, injury_name, duration, duration, current_week))
        except:
            pass
        
        conn.commit()
        conn.close()
        
        # Aggiungi notizia
        self.db.add_news(
            f" INFORTUNIO! {player['name']} {player['surname']}",
            f"{player['name']} {player['surname']} ha subito un {injury_name.lower()}. "
            f"Fuori per {duration} settiman{'a' if duration == 1 else 'e'}.",
            'injury'
        )
        
        return {
            'player_id': player_id,
            'player_name': f"{player['name']} {player['surname']}",
            'injury_type': injury_type,
            'injury_name': injury_name,
            'duration': duration
        }
    
    def heal_injuries(self):
        """Recupero settimanale da infortuni"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        try:
            # Riduci settimane rimanenti
            cursor.execute("""
                UPDATE injuries 
                SET remaining_weeks = remaining_weeks - 1
                WHERE remaining_weeks > 0
            """)
            
            # Trova giocatrici guarite
            cursor.execute("""
                SELECT i.*, p.name, p.surname
                FROM injuries i
                JOIN players p ON i.player_id = p.id
                WHERE i.remaining_weeks = 0
            """)
            
            healed = cursor.fetchall()
            
            for injury in healed:
                # Ripristina fitness
                cursor.execute("""
                    UPDATE players 
                    SET fitness = 85
                    WHERE id = ?
                """, (injury['player_id'],))
                
                # Notizia
                self.db.add_news(
                    f" RECUPERO! {injury['name']} {injury['surname']}",
                    f"{injury['name']} {injury['surname']} si  ripresa da {injury['injury_name']} "
                    f"ed  disponibile per la selezione.",
                    'recovery'
                )
            
            # Rimuovi infortuni guariti
            cursor.execute("DELETE FROM injuries WHERE remaining_weeks <= 0")
            
            conn.commit()
        except:
            pass
        
        conn.close()
    
    def get_injured_players(self, team_id: int) -> List[Dict]:
        """Lista giocatrici infortunate"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                SELECT i.*, p.name, p.surname, p.position
                FROM injuries i
                JOIN players p ON i.player_id = p.id
                WHERE p.team_id = ? AND i.remaining_weeks > 0
                ORDER BY i.remaining_weeks DESC
            """, (team_id,))
            
            injured = [dict(row) for row in cursor.fetchall()]
        except:
            injured = []
        
        conn.close()
        return injured
    
    def issue_card(self, player_id: int, card_type: str = 'yellow') -> Dict:
        """Assegna cartellino a giocatrice"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM players WHERE id = ?", (player_id,))
        player = dict(cursor.fetchone())
        
        # Crea tabella cartellini se non esiste
        try:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS cards (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    player_id INTEGER,
                    card_type TEXT,
                    match_round INTEGER,
                    suspension_rounds INTEGER DEFAULT 0,
                    FOREIGN KEY (player_id) REFERENCES players(id)
                )
            """)
        except:
            pass
        
        game_state = self.db.get_game_state()
        current_round = game_state['current_round'] if game_state else 1
        
        suspension = 0
        
        if card_type == 'yellow':
            # Conta gialli stagionali
            cursor.execute("""
                SELECT COUNT(*) as count FROM cards 
                WHERE player_id = ? AND card_type = 'yellow'
            """, (player_id,))
            
            yellow_count = cursor.fetchone()['count']
            
            # Ogni 5 gialli = 1 turno squalifica
            if (yellow_count + 1) % 5 == 0:
                suspension = 1
        
        elif card_type == 'red':
            suspension = 2  # Rosso diretto = 2 turni
        
        # Registra cartellino
        cursor.execute("""
            INSERT INTO cards (player_id, card_type, match_round, suspension_rounds)
            VALUES (?, ?, ?, ?)
        """, (player_id, card_type, current_round, suspension))
        
        conn.commit()
        conn.close()
        
        if suspension > 0:
            self.db.add_news(
                f" SQUALIFICA! {player['name']} {player['surname']}",
                f"{player['name']} {player['surname']} squalificata per {suspension} "
                f"giorn{'ata' if suspension == 1 else 'ate'}.",
                'suspension'
            )
        
        return {
            'player_id': player_id,
            'player_name': f"{player['name']} {player['surname']}",
            'card_type': card_type,
            'suspension': suspension
        }
    
    def check_suspensions(self, team_id: int) -> List[Dict]:
        """Controlla giocatrici squalificate"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        try:
            game_state = self.db.get_game_state()
            current_round = game_state['current_round'] if game_state else 1
            
            cursor.execute("""
                SELECT c.*, p.name, p.surname, p.position
                FROM cards c
                JOIN players p ON c.player_id = p.id
                WHERE p.team_id = ? 
                  AND c.suspension_rounds > 0
                  AND c.match_round >= ?
                ORDER BY c.suspension_rounds DESC
            """, (team_id, current_round - 3))
            
            suspended = [dict(row) for row in cursor.fetchall()]
        except:
            suspended = []
        
        conn.close()
        return suspended
    
    def reduce_suspensions(self):
        """Riduce turni di squalifica dopo ogni giornata"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                UPDATE cards 
                SET suspension_rounds = suspension_rounds - 1
                WHERE suspension_rounds > 0
            """)
            
            conn.commit()
        except:
            pass
        
        conn.close()
    
    def get_player_discipline_record(self, player_id: int) -> Dict:
        """Storico disciplinare giocatrice"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                SELECT 
                    COUNT(CASE WHEN card_type = 'yellow' THEN 1 END) as yellows,
                    COUNT(CASE WHEN card_type = 'red' THEN 1 END) as reds,
                    SUM(suspension_rounds) as total_suspensions
                FROM cards
                WHERE player_id = ?
            """, (player_id,))
            
            record = dict(cursor.fetchone())
        except:
            record = {'yellows': 0, 'reds': 0, 'total_suspensions': 0}
        
        conn.close()
        return record
