"""
DONNA FC: Underground Manager - Transfer Market System
Sistema calciomercato completo
"""

import random
from typing import List, Dict, Optional

class TransferMarket:
    
    def __init__(self, db_manager):
        self.db = db_manager
    
    def get_available_players(self, max_results: int = 20) -> List[Dict]:
        """Recupera giocatrici disponibili sul mercato (senza squadra o trasferibili)"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        # Prendi giocatrici da altre squadre
        cursor.execute("""
            SELECT p.*, t.name as team_name 
            FROM players p
            LEFT JOIN teams t ON p.team_id = t.id
            WHERE t.is_player_team = 0
            ORDER BY p.overall DESC
            LIMIT ?
        """, (max_results,))
        
        players = [dict(row) for row in cursor.fetchall()]
        conn.close()
        
        return players
    
    def search_players(self, filters: Dict) -> List[Dict]:
        """Cerca giocatrici con filtri"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        query = """
            SELECT p.*, t.name as team_name 
            FROM players p
            LEFT JOIN teams t ON p.team_id = t.id
            WHERE t.is_player_team = 0
        """
        params = []
        
        if filters.get('position'):
            query += " AND p.position = ?"
            params.append(filters['position'])
        
        if filters.get('min_overall'):
            query += " AND p.overall >= ?"
            params.append(filters['min_overall'])
        
        if filters.get('max_value'):
            query += " AND p.value <= ?"
            params.append(filters['max_value'])
        
        if filters.get('nationality'):
            query += " AND p.nationality = ?"
            params.append(filters['nationality'])
        
        query += " ORDER BY p.overall DESC LIMIT 50"
        
        cursor.execute(query, params)
        players = [dict(row) for row in cursor.fetchall()]
        conn.close()
        
        return players
    
    def make_offer(self, player_id: int, buyer_team_id: int, offer_amount: float) -> Dict:
        """Fai un'offerta per una giocatrice"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        # Recupera giocatrice
        cursor.execute("SELECT * FROM players WHERE id = ?", (player_id,))
        player = dict(cursor.fetchone())
        
        seller_team_id = player['team_id']
        
        # Recupera squadre
        buyer_team = self.db.get_team(buyer_team_id)
        seller_team = self.db.get_team(seller_team_id)
        
        # Verifica budget
        if buyer_team['budget'] < offer_amount:
            conn.close()
            return {
                'success': False,
                'message': ' Budget insufficiente!',
                'required': offer_amount,
                'available': buyer_team['budget']
            }
        
        # Calcola accettazione offerta
        fair_value = player['value']
        offer_ratio = offer_amount / fair_value
        
        # Probabilit accettazione basata su offerta
        if offer_ratio >= 1.3:  # 130% del valore
            acceptance_chance = 0.95
        elif offer_ratio >= 1.15:  # 115% del valore
            acceptance_chance = 0.75
        elif offer_ratio >= 1.0:  # 100% del valore
            acceptance_chance = 0.50
        elif offer_ratio >= 0.85:  # 85% del valore
            acceptance_chance = 0.25
        else:  # Sotto 85%
            acceptance_chance = 0.10
        
        # Modifica per reputazione
        buyer_reputation = buyer_team['reputation']
        if buyer_reputation > 70:
            acceptance_chance += 0.10
        elif buyer_reputation < 40:
            acceptance_chance -= 0.10
        
        acceptance_chance = max(0.05, min(0.98, acceptance_chance))
        
        # Decisione
        accepted = random.random() < acceptance_chance
        
        if accepted:
            # Esegui trasferimento
            cursor.execute("""
                UPDATE players SET team_id = ?, morale = 80
                WHERE id = ?
            """, (buyer_team_id, player_id))
            
            # Aggiorna budget
            self.db.update_team_budget(buyer_team_id, -offer_amount)
            self.db.update_team_budget(seller_team_id, offer_amount)
            
            conn.commit()
            
            # Aggiungi notizia
            self.db.add_news(
                f" TRASFERIMENTO! {player['name']} {player['surname']}",
                f"{player['name']} {player['surname']} si trasferisce a {buyer_team['name']} "
                f"per {offer_amount:,.0f}. La giocatrice ha firmato immediatamente.",
                'transfer'
            )
            
            conn.close()
            
            return {
                'success': True,
                'accepted': True,
                'message': f" {player['name']} {player['surname']}  ora nella tua squadra!",
                'player': player,
                'amount': offer_amount
            }
        else:
            conn.close()
            
            # Notizia rifiuto
            self.db.add_news(
                f" Offerta Rifiutata",
                f"{seller_team['name']} ha rifiutato l'offerta di {buyer_team['name']} "
                f"per {player['name']} {player['surname']} ({offer_amount:,.0f}).",
                'transfer'
            )
            
            return {
                'success': True,
                'accepted': False,
                'message': f" Offerta rifiutata! {seller_team['name']} vuole di pi.",
                'suggested_offer': fair_value * 1.2
            }
    
    def sell_player(self, player_id: int, asking_price: float) -> Dict:
        """Metti in vendita una giocatrice"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM players WHERE id = ?", (player_id,))
        player = dict(cursor.fetchone())
        
        # Interesse da altre squadre (simulato)
        fair_value = player['value']
        price_ratio = asking_price / fair_value
        
        if price_ratio <= 0.8:  # Prezzo stracciato
            interest_chance = 0.90
        elif price_ratio <= 1.0:  # Prezzo giusto
            interest_chance = 0.65
        elif price_ratio <= 1.2:  # Leggermente alto
            interest_chance = 0.35
        else:  # Troppo alto
            interest_chance = 0.10
        
        if random.random() < interest_chance:
            # Offerta ricevuta
            offer_amount = asking_price * random.uniform(0.85, 1.0)
            
            # Trova squadra acquirente casuale
            cursor.execute("""
                SELECT id, name FROM teams 
                WHERE is_player_team = 0 
                ORDER BY RANDOM() 
                LIMIT 1
            """)
            buyer = dict(cursor.fetchone())
            
            # Trasferisci
            cursor.execute("""
                UPDATE players SET team_id = ?
                WHERE id = ?
            """, (buyer['id'], player_id))
            
            # Aggiungi soldi
            game_state = self.db.get_game_state()
            self.db.update_team_budget(game_state['player_team_id'], offer_amount)
            
            conn.commit()
            
            # Notizia
            self.db.add_news(
                f" VENDITA! {player['name']} {player['surname']}",
                f"{player['name']} {player['surname']} venduta a {buyer['name']} "
                f"per {offer_amount:,.0f}.",
                'transfer'
            )
            
            conn.close()
            
            return {
                'success': True,
                'sold': True,
                'message': f" {player['name']} {player['surname']} venduta per {offer_amount:,.0f}!",
                'amount': offer_amount,
                'buyer': buyer['name']
            }
        else:
            conn.close()
            
            return {
                'success': True,
                'sold': False,
                'message': f" Nessuna offerta per {player['name']} {player['surname']}. Prova a ridurre il prezzo.",
                'suggested_price': fair_value * 0.9
            }
    
    def loan_player(self, player_id: int, target_team_id: int, duration: int = 1) -> Dict:
        """Presta una giocatrice (feature futura)"""
        # TODO: Implementare sistema prestiti
        pass
    
    def get_transfer_suggestions(self, team_id: int) -> Dict:
        """Suggerisci trasferimenti basati su necessit squadra"""
        players = self.db.get_team_players(team_id)
        
        # Analizza rosa
        positions = {}
        for player in players:
            pos = player['position']
            if pos not in positions:
                positions[pos] = []
            positions[pos].append(player)
        
        suggestions = {
            'weak_positions': [],
            'recommended_players': []
        }
        
        # Posizioni deboli
        required_positions = {
            'GK': 2,
            'CB': 3,
            'LB': 1,
            'RB': 1,
            'CDM': 2,
            'CM': 2,
            'CAM': 1,
            'LW': 1,
            'RW': 1,
            'ST': 2
        }
        
        for pos, required in required_positions.items():
            current_count = len(positions.get(pos, []))
            if current_count < required:
                suggestions['weak_positions'].append({
                    'position': pos,
                    'current': current_count,
                    'needed': required - current_count
                })
        
        # Cerca giocatrici per posizioni deboli
        for weak_pos in suggestions['weak_positions']:
            available = self.search_players({
                'position': weak_pos['position'],
                'min_overall': 60
            })
            
            if available:
                suggestions['recommended_players'].extend(available[:3])
        
        return suggestions
