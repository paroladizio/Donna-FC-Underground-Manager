"""
DONNA FC: Underground Manager - Training System
Sistema allenamenti per sviluppo giocatrici
"""

import random
from typing import Dict, List, Optional
from datetime import datetime

class TrainingSystem:
    
    TRAINING_TYPES = {
        'fitness': {
            'name': 'Preparazione Fisica',
            'description': 'Migliora resistenza, velocit e forza fisica',
            'attributes': ['pace', 'physical'],
            'cost': 5000,
            'duration': 1,
            'improvement': (1, 3),
            'injury_risk': 0.05
        },
        'technical': {
            'name': 'Tecnica Individuale',
            'description': 'Migliora controllo palla, dribbling e tocco',
            'attributes': ['dribbling', 'shooting'],
            'cost': 7000,
            'duration': 1,
            'improvement': (1, 2),
            'injury_risk': 0.02
        },
        'tactical': {
            'name': 'Tattica e Posizionamento',
            'description': 'Migliora visione di gioco e passaggi',
            'attributes': ['passing'],
            'cost': 6000,
            'duration': 1,
            'improvement': (1, 2),
            'injury_risk': 0.01
        },
        'defensive': {
            'name': 'Allenamento Difensivo',
            'description': 'Migliora marcatura e contrasti',
            'attributes': ['defending', 'physical'],
            'cost': 6000,
            'duration': 1,
            'improvement': (1, 3),
            'injury_risk': 0.03
        },
        'finishing': {
            'name': 'Finalizzazione',
            'description': 'Migliora precisione e potenza del tiro',
            'attributes': ['shooting'],
            'cost': 8000,
            'duration': 1,
            'improvement': (2, 4),
            'injury_risk': 0.02
        },
        'intensive': {
            'name': 'Ritiro Intensivo',
            'description': 'Migliora tutti gli attributi ma alto rischio infortuni',
            'attributes': ['pace', 'shooting', 'passing', 'dribbling', 'defending', 'physical'],
            'cost': 20000,
            'duration': 2,
            'improvement': (1, 2),
            'injury_risk': 0.15
        }
    }
    
    SPECIAL_TRAININGS = {
        'youth_development': {
            'name': 'Programma Giovani Talenti',
            'description': 'Doppio miglioramento per giocatrici under 23',
            'age_requirement': (18, 23),
            'cost': 15000,
            'duration': 2,
            'multiplier': 2.0
        },
        'veteran_maintenance': {
            'name': 'Mantenimento Veterane',
            'description': 'Previene calo attributi per over 30',
            'age_requirement': (30, 99),
            'cost': 10000,
            'duration': 1,
            'prevents_decline': True
        }
    }
    
    def __init__(self, db_manager):
        self.db = db_manager
    
    def assign_training(self, player_id: int, training_type: str, team_id: int) -> Dict:
        """Assegna allenamento a giocatrice"""
        
        if training_type not in self.TRAINING_TYPES:
            return {'success': False, 'message': 'Tipo allenamento non valido'}
        
        training = self.TRAINING_TYPES[training_type]
        
        # Verifica budget
        team = self.db.get_team(team_id)
        if team['budget'] < training['cost']:
            return {
                'success': False,
                'message': f"Budget insufficiente! Servono {training['cost']:,.0f}",
                'required': training['cost'],
                'available': team['budget']
            }
        
        # Recupera giocatrice
        conn = self.db.connect()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM players WHERE id = ?", (player_id,))
        player = dict(cursor.fetchone())
        conn.close()
        
        # Verifica fitness
        if player['fitness'] < 70:
            return {
                'success': False,
                'message': f"{player['name']} {player['surname']}  troppo stanca (fitness {player['fitness']})"
            }
        
        conn = self.db.connect()
        cursor = conn.cursor()
        try:
            cursor.execute("""CREATE TABLE IF NOT EXISTS training_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                player_id INTEGER, training_type TEXT,
                start_week INTEGER, duration INTEGER,
                completed BOOLEAN DEFAULT 0,
                FOREIGN KEY (player_id) REFERENCES players(id))""")
            cursor.execute("SELECT total_weeks FROM game_state WHERE id = 1")
            row = cursor.fetchone()
            current_week = row["total_weeks"] if row else 0
            cursor.execute("INSERT INTO training_sessions (player_id, training_type, start_week, duration) VALUES (?,?,?,?)",
                (player_id, training_type, current_week, training["duration"]))
            cursor.execute("UPDATE teams SET budget = budget - ? WHERE id = ?", (training["cost"], team_id))
            new_fitness = max(50, player["fitness"] - 10)
            cursor.execute("UPDATE players SET fitness = ? WHERE id = ?", (new_fitness, player_id))
            conn.commit()
        except Exception as ex:
            conn.rollback()
            conn.close()
            return {"success": False, "message": f"Errore DB: {ex}"}
        conn.close()
        
        # Check infortunio
        if random.random() < training['injury_risk']:
            # Infortunio durante allenamento
            from injuries_cards import InjuryCardsSystem
            injury_system = InjuryCardsSystem(self.db)
            injury = injury_system._generate_injury(player_id)
            
            return {
                'success': True,
                'injured': True,
                'message': f" {player['name']} {player['surname']} si  infortunata durante l'allenamento!",
                'injury': injury
            }
        
        self.db.add_news(
            f" Allenamento: {player['name']} {player['surname']}",
            f"{player['name']} {player['surname']} inizia {training['name']}. "
            f"Durata: {training['duration']} settiman{'a' if training['duration'] == 1 else 'e'}.",
            'training'
        )
        
        return {
            'success': True,
            'injured': False,
            'message': f" {player['name']} {player['surname']} inizia {training['name']}!",
            'training': training
        }
    
    def complete_trainings(self):
        """Completa allenamenti terminati"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        try:
            game_state = self.db.get_game_state()
            current_week = game_state['total_weeks'] if game_state else 0
            
            # Trova allenamenti completati
            cursor.execute("""
                SELECT t.*, p.name, p.surname, p.age
                FROM training_sessions t
                JOIN players p ON t.player_id = p.id
                WHERE t.completed = 0 
                  AND (t.start_week + t.duration) <= ?
            """, (current_week,))
            
            completed = cursor.fetchall()
            
            for training in completed:
                player_id = training['player_id']
                training_type = training['training_type']
                
                if training_type in self.TRAINING_TYPES:
                    training_data = self.TRAINING_TYPES[training_type]
                    
                    # Migliora attributi
                    improvements = self._improve_player(player_id, training_data)
                    
                    # Segna come completato
                    cursor.execute("""
                        UPDATE training_sessions SET completed = 1 WHERE id = ?
                    """, (training['id'],))
                    
                    # Notizia
                    self.db.add_news(
                        f" Allenamento Completato: {training['name']} {training['surname']}",
                        f"{training['name']} {training['surname']} ha completato {training_data['name']}. "
                        f"Miglioramenti: {', '.join([f'{k}: +{v}' for k, v in improvements.items()])}",
                        'training'
                    )
            
            conn.commit()
        except Exception as e:
            print(f"Error completing trainings: {e}")
        
        conn.close()
    
    def _improve_player(self, player_id: int, training: Dict) -> Dict:
        """Migliora attributi giocatrice"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM players WHERE id = ?", (player_id,))
        player = dict(cursor.fetchone())
        
        improvements = {}
        
        for attribute in training['attributes']:
            # Calcola miglioramento
            min_imp, max_imp = training['improvement']
            improvement = random.randint(min_imp, max_imp)
            
            # Limite basato su et
            current_value = player[attribute]
            age = player['age']
            
            # Giovani migliorano di pi
            if age < 23:
                improvement = int(improvement * 1.5)
            elif age > 30:
                improvement = max(1, int(improvement * 0.7))
            
            # Difficolt crescente con overall alto
            if current_value > 85:
                improvement = max(1, improvement // 2)
            
            new_value = min(99, current_value + improvement)
            
            # Aggiorna
            cursor.execute(f"""
                UPDATE players SET {attribute} = ? WHERE id = ?
            """, (new_value, player_id))
            
            improvements[attribute] = improvement
        
        # Ricalcola overall
        new_overall = self._calculate_overall(player_id)
        cursor.execute("""
            UPDATE players SET overall = ? WHERE id = ?
        """, (new_overall, player_id))
        
        conn.commit()
        conn.close()
        
        return improvements
    
    def _calculate_overall(self, player_id: int) -> int:
        """Ricalcola overall basato su attributi"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM players WHERE id = ?", (player_id,))
        player = dict(cursor.fetchone())
        conn.close()
        
        # Media pesata per posizione
        position = player['position']
        
        if position == 'GK':
            overall = (player['defending'] * 0.4 + player['physical'] * 0.3 + 
                      player['pace'] * 0.15 + player['passing'] * 0.15)
        elif position in ['CB', 'LB', 'RB']:
            overall = (player['defending'] * 0.35 + player['physical'] * 0.25 + 
                      player['pace'] * 0.2 + player['passing'] * 0.2)
        elif position in ['CDM', 'CM']:
            overall = (player['passing'] * 0.3 + player['physical'] * 0.2 + 
                      player['defending'] * 0.2 + player['pace'] * 0.15 + 
                      player['dribbling'] * 0.15)
        elif position == 'CAM':
            overall = (player['passing'] * 0.3 + player['dribbling'] * 0.25 + 
                      player['shooting'] * 0.25 + player['pace'] * 0.2)
        elif position in ['LW', 'RW']:
            overall = (player['pace'] * 0.3 + player['dribbling'] * 0.25 + 
                      player['shooting'] * 0.25 + player['passing'] * 0.2)
        else:  # ST
            overall = (player['shooting'] * 0.35 + player['physical'] * 0.25 + 
                      player['pace'] * 0.2 + player['dribbling'] * 0.2)
        
        return int(overall)
    
    def get_active_trainings(self, team_id: int) -> List[Dict]:
        """Lista allenamenti attivi"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        try:
            game_state = self.db.get_game_state()
            current_week = game_state['total_weeks'] if game_state else 0
            
            cursor.execute("""
                SELECT t.*, p.name, p.surname, p.position
                FROM training_sessions t
                JOIN players p ON t.player_id = p.id
                WHERE p.team_id = ? 
                  AND t.completed = 0
                ORDER BY (t.start_week + t.duration) ASC
            """, (team_id,))
            
            trainings = []
            for row in cursor.fetchall():
                training_dict = dict(row)
                training_dict['weeks_remaining'] = (training_dict['start_week'] + 
                                                    training_dict['duration'] - current_week)
                trainings.append(training_dict)
        except:
            trainings = []
        
        conn.close()
        return trainings
    
    def get_training_recommendations(self, player_id: int) -> List[str]:
        """Suggerisci allenamenti per giocatrice"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM players WHERE id = ?", (player_id,))
        player = dict(cursor.fetchone())
        conn.close()
        
        recommendations = []
        
        # Trova attributi pi bassi
        attributes = {
            'pace': player['pace'],
            'shooting': player['shooting'],
            'passing': player['passing'],
            'dribbling': player['dribbling'],
            'defending': player['defending'],
            'physical': player['physical']
        }
        
        sorted_attrs = sorted(attributes.items(), key=lambda x: x[1])
        weakest = sorted_attrs[:2]
        
        # Suggerisci allenamenti che migliorano attributi deboli
        for training_type, training_data in self.TRAINING_TYPES.items():
            for weak_attr, _ in weakest:
                if weak_attr in training_data['attributes']:
                    recommendations.append(training_type)
                    break
        
        return list(set(recommendations))[:3]
