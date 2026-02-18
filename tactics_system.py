"""
DONNA FC: Underground Manager - Tactics System
Sistema tattiche e formazioni personalizzabili
"""

from typing import Dict, List, Optional
import random

class TacticsSystem:
    
    FORMATIONS = {
        '4-4-2': {
            'name': '4-4-2 Classico',
            'description': 'Formazione equilibrata, ideale per squadre complete',
            'positions': {
                'GK': 1, 'LB': 1, 'CB': 2, 'RB': 1,
                'LM': 1, 'CM': 2, 'RM': 1, 'ST': 2
            },
            'style': 'balanced',
            'attack_bonus': 0,
            'defense_bonus': 0,
            'control_bonus': 0
        },
        '4-3-3': {
            'name': '4-3-3 Offensivo',
            'description': 'Formazione d\'attacco con ali larghe',
            'positions': {
                'GK': 1, 'LB': 1, 'CB': 2, 'RB': 1,
                'CDM': 1, 'CM': 2, 'LW': 1, 'RW': 1, 'ST': 1
            },
            'style': 'attacking',
            'attack_bonus': 10,
            'defense_bonus': -5,
            'control_bonus': 5
        },
        '3-5-2': {
            'name': '3-5-2 Centrocampo',
            'description': 'Dominio a centrocampo, richiede terzini versatili',
            'positions': {
                'GK': 1, 'CB': 3, 'LWB': 1, 'CDM': 1, 
                'CM': 2, 'RWB': 1, 'ST': 2
            },
            'style': 'control',
            'attack_bonus': 0,
            'defense_bonus': 0,
            'control_bonus': 15
        },
        '5-3-2': {
            'name': '5-3-2 Difensivo',
            'description': 'Formazione ultra-difensiva, per proteggere il risultato',
            'positions': {
                'GK': 1, 'LB': 1, 'CB': 3, 'RB': 1,
                'CDM': 2, 'CM': 1, 'ST': 2
            },
            'style': 'defensive',
            'attack_bonus': -10,
            'defense_bonus': 15,
            'control_bonus': -5
        },
        '4-2-3-1': {
            'name': '4-2-3-1 Moderno',
            'description': 'Formazione moderna con trequartista',
            'positions': {
                'GK': 1, 'LB': 1, 'CB': 2, 'RB': 1,
                'CDM': 2, 'LM': 1, 'CAM': 1, 'RM': 1, 'ST': 1
            },
            'style': 'balanced',
            'attack_bonus': 5,
            'defense_bonus': 5,
            'control_bonus': 10
        },
        '4-1-4-1': {
            'name': '4-1-4-1 Falso Nueve',
            'description': 'Attaccante arretrato, gioco corto',
            'positions': {
                'GK': 1, 'LB': 1, 'CB': 2, 'RB': 1,
                'CDM': 1, 'LM': 1, 'CM': 2, 'RM': 1, 'CF': 1
            },
            'style': 'possession',
            'attack_bonus': 5,
            'defense_bonus': 0,
            'control_bonus': 15
        }
    }
    
    MENTALITY = {
        'ultra_defensive': {
            'name': 'Ultra Difensivo',
            'description': 'Tutti dietro la palla',
            'attack_modifier': -15,
            'defense_modifier': 20,
            'injury_risk': 0.02,
            'morale_impact': -5
        },
        'defensive': {
            'name': 'Difensivo',
            'description': 'Priorit alla fase difensiva',
            'attack_modifier': -10,
            'defense_modifier': 15,
            'injury_risk': 0.03,
            'morale_impact': -2
        },
        'balanced': {
            'name': 'Equilibrato',
            'description': 'Gioco bilanciato',
            'attack_modifier': 0,
            'defense_modifier': 0,
            'injury_risk': 0.05,
            'morale_impact': 0
        },
        'attacking': {
            'name': 'Offensivo',
            'description': 'Pressione costante',
            'attack_modifier': 10,
            'defense_modifier': -10,
            'injury_risk': 0.07,
            'morale_impact': 3
        },
        'ultra_attacking': {
            'name': 'Ultra Offensivo',
            'description': 'All-in attack!',
            'attack_modifier': 15,
            'defense_modifier': -20,
            'injury_risk': 0.10,
            'morale_impact': 5
        }
    }
    
    INSTRUCTIONS = {
        'play_style': {
            'possession': {'name': 'Possesso Palla', 'control': 15, 'attack': -5},
            'counter_attack': {'name': 'Contropiede', 'attack': 10, 'defense': 5},
            'direct': {'name': 'Gioco Diretto', 'attack': 5, 'physical': 10},
            'tiki_taka': {'name': 'Tiki-Taka', 'passing': 15, 'pace': -5}
        },
        'pressing': {
            'high': {'name': 'Pressing Alto', 'attack': 10, 'fitness_drain': 20},
            'medium': {'name': 'Pressing Medio', 'defense': 5, 'fitness_drain': 10},
            'low': {'name': 'Pressing Basso', 'defense': 15, 'fitness_drain': 5}
        },
        'width': {
            'narrow': {'name': 'Gioco Stretto', 'control': 10},
            'balanced': {'name': 'Larghezza Normale', 'balance': 5},
            'wide': {'name': 'Gioco Largo', 'attack': 10}
        }
    }
    
    def __init__(self, db_manager):
        self.db = db_manager
    
    def set_formation(self, team_id: int, formation: str) -> Dict:
        """Imposta formazione squadra"""
        
        if formation not in self.FORMATIONS:
            return {'success': False, 'message': 'Formazione non valida'}
        
        conn = self.db.connect()
        cursor = conn.cursor()
        
        # Crea tabella tattiche se non esiste
        try:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS team_tactics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    team_id INTEGER UNIQUE,
                    formation TEXT DEFAULT '4-4-2',
                    mentality TEXT DEFAULT 'balanced',
                    play_style TEXT DEFAULT 'balanced',
                    pressing TEXT DEFAULT 'medium',
                    width TEXT DEFAULT 'balanced',
                    FOREIGN KEY (team_id) REFERENCES teams(id)
                )
            """)
        except:
            pass
        
        # Aggiorna o inserisci
        cursor.execute("""
            INSERT INTO team_tactics (team_id, formation)
            VALUES (?, ?)
            ON CONFLICT(team_id) DO UPDATE SET formation = ?
        """, (team_id, formation, formation))
        
        conn.commit()
        conn.close()
        
        formation_data = self.FORMATIONS[formation]
        
        self.db.add_news(
            f" Nuova Formazione: {formation_data['name']}",
            f"La squadra adotta il {formation}. {formation_data['description']}",
            'tactics'
        )
        
        return {
            'success': True,
            'message': f" Formazione {formation} impostata!",
            'formation': formation_data
        }
    
    def set_mentality(self, team_id: int, mentality: str) -> Dict:
        """Imposta mentalit di gioco"""
        
        if mentality not in self.MENTALITY:
            return {'success': False, 'message': 'Mentalit non valida'}
        
        conn = self.db.connect()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO team_tactics (team_id, mentality)
            VALUES (?, ?)
            ON CONFLICT(team_id) DO UPDATE SET mentality = ?
        """, (team_id, mentality, mentality))
        
        conn.commit()
        conn.close()
        
        mentality_data = self.MENTALITY[mentality]
        
        return {
            'success': True,
            'message': f" Mentalit {mentality_data['name']} impostata!",
            'mentality': mentality_data
        }
    
    def set_instructions(self, team_id: int, instructions: Dict) -> Dict:
        """Imposta istruzioni dettagliate"""
        
        conn = self.db.connect()
        cursor = conn.cursor()
        
        # Validate instructions
        play_style = instructions.get('play_style', 'balanced')
        pressing = instructions.get('pressing', 'medium')
        width = instructions.get('width', 'balanced')
        
        cursor.execute("""
            INSERT INTO team_tactics (team_id, play_style, pressing, width)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(team_id) DO UPDATE SET 
                play_style = ?,
                pressing = ?,
                width = ?
        """, (team_id, play_style, pressing, width, play_style, pressing, width))
        
        conn.commit()
        conn.close()
        
        return {
            'success': True,
            'message': ' Istruzioni tattiche aggiornate!'
        }
    
    def get_team_tactics(self, team_id: int) -> Dict:
        """Recupera tattiche squadra"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                SELECT * FROM team_tactics WHERE team_id = ?
            """, (team_id,))
            
            row = cursor.fetchone()
            
            if row:
                tactics = dict(row)
            else:
                # Default tactics
                tactics = {
                    'team_id': team_id,
                    'formation': '4-4-2',
                    'mentality': 'balanced',
                    'play_style': 'balanced',
                    'pressing': 'medium',
                    'width': 'balanced'
                }
                
                # Salva default
                cursor.execute("""
                    INSERT INTO team_tactics (team_id, formation, mentality)
                    VALUES (?, ?, ?)
                """, (team_id, '4-4-2', 'balanced'))
                conn.commit()
        except:
            tactics = {
                'formation': '4-4-2',
                'mentality': 'balanced'
            }
        
        conn.close()
        
        # Arricchisci con dati completi
        tactics['formation_data'] = self.FORMATIONS.get(tactics['formation'], self.FORMATIONS['4-4-2'])
        tactics['mentality_data'] = self.MENTALITY.get(tactics['mentality'], self.MENTALITY['balanced'])
        
        return tactics
    
    def calculate_tactical_advantage(self, home_team_id: int, away_team_id: int) -> Dict:
        """Calcola vantaggio tattico tra due squadre"""
        
        home_tactics = self.get_team_tactics(home_team_id)
        away_tactics = self.get_team_tactics(away_team_id)
        
        # Analizza matchup
        home_bonus = 0
        away_bonus = 0
        
        # Counter-tactics
        if home_tactics['mentality'] == 'ultra_attacking' and away_tactics['mentality'] == 'ultra_defensive':
            away_bonus += 10  # Difesa batte attacco cieco
        elif home_tactics['mentality'] == 'defensive' and away_tactics['mentality'] == 'attacking':
            home_bonus += 5  # Contropiede efficace
        
        # Formation counters
        home_formation = home_tactics['formation']
        away_formation = away_tactics['formation']
        
        if home_formation == '4-3-3' and away_formation == '5-3-2':
            away_bonus += 5  # 5 difensori contro 3 attaccanti
        elif home_formation == '3-5-2' and away_formation == '4-4-2':
            home_bonus += 5  # Superiorit numerica a centrocampo
        
        return {
            'home_bonus': home_bonus,
            'away_bonus': away_bonus,
            'home_tactics': home_tactics,
            'away_tactics': away_tactics
        }
    
    def get_formation_suggestions(self, team_id: int) -> List[Dict]:
        """Suggerisci formazioni in base alla rosa"""
        
        players = self.db.get_team_players(team_id)
        
        # Conta per posizione
        positions = {}
        for player in players:
            pos = player['position']
            if pos not in positions:
                positions[pos] = []
            positions[pos].append(player)
        
        suggestions = []
        
        # Analizza quale formazione si adatta meglio
        for formation_id, formation_data in self.FORMATIONS.items():
            suitable = True
            score = 0
            
            for pos, count in formation_data['positions'].items():
                # Mappa posizioni
                available_positions = self._map_position(pos, positions)
                available_count = sum(len(positions.get(p, [])) for p in available_positions)
                
                if available_count < count:
                    suitable = False
                    break
                
                # Calcola qualit
                best_players = []
                for p in available_positions:
                    best_players.extend(positions.get(p, []))
                best_players.sort(key=lambda x: x['overall'], reverse=True)
                
                if best_players:
                    avg_quality = sum(p['overall'] for p in best_players[:count]) / count
                    score += avg_quality
            
            if suitable:
                suggestions.append({
                    'formation': formation_id,
                    'data': formation_data,
                    'suitability_score': score
                })
        
        suggestions.sort(key=lambda x: x['suitability_score'], reverse=True)
        return suggestions[:3]
    
    def _map_position(self, tactical_pos: str, positions_dict: Dict) -> List[str]:
        """Mappa posizione tattica a posizioni giocatrici"""
        mapping = {
            'GK': ['GK'],
            'LB': ['LB'], 'CB': ['CB'], 'RB': ['RB'],
            'LWB': ['LB', 'LM'], 'RWB': ['RB', 'RM'],
            'CDM': ['CDM', 'CM'], 'CM': ['CM', 'CDM', 'CAM'],
            'CAM': ['CAM', 'CM'], 'LM': ['LM', 'LW'], 'RM': ['RM', 'RW'],
            'LW': ['LW', 'LM'], 'RW': ['RW', 'RM'],
            'ST': ['ST'], 'CF': ['ST', 'CAM']
        }
        
        return mapping.get(tactical_pos, [tactical_pos])
