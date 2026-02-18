"""
DONNA FC: Underground Manager - Underground Operations
Sistema operazioni illegali e mafia
"""

import random
from typing import Dict, List, Optional
from datetime import datetime

class UndergroundSystem:
    
    OPERATIONS = {
        'bribe_referee': {
            'name': 'Corrompere l\'Arbitro',
            'description': 'Aumenta le probabilit di decisioni favorevoli nella prossima partita',
            'base_cost': 50000,
            'success_rate': 0.70,
            'risk_level': 'medio',
            'effects': {'match_bonus': 0.15, 'reputation_risk': -5}
        },
        'doping': {
            'name': 'Sostanze Dopanti',
            'description': 'Migliora temporaneamente le prestazioni delle giocatrici',
            'base_cost': 30000,
            'success_rate': 0.80,
            'risk_level': 'alto',
            'effects': {'fitness_bonus': 20, 'reputation_risk': -10}
        },
        'intimidate_opponent': {
            'name': 'Intimidazione Avversarie',
            'description': 'Invia "messaggi" alle giocatrici avversarie per ridurre il loro morale',
            'base_cost': 20000,
            'success_rate': 0.75,
            'risk_level': 'basso',
            'effects': {'opponent_morale': -15, 'reputation_risk': -3}
        },
        'steal_tactics': {
            'name': 'Rubare Tattiche',
            'description': 'Ottieni informazioni sulla formazione e tattica avversaria',
            'base_cost': 15000,
            'success_rate': 0.85,
            'risk_level': 'basso',
            'effects': {'tactical_advantage': True, 'reputation_risk': -2}
        },
        'fix_match': {
            'name': 'Combinare la Partita',
            'description': 'Corrompere giocatrici avversarie per perdere intenzionalmente',
            'base_cost': 150000,
            'success_rate': 0.50,
            'risk_level': 'estremo',
            'effects': {'guaranteed_win': True, 'reputation_risk': -25}
        },
        'blackmail_player': {
            'name': 'Ricattare Giocatrice',
            'description': 'Usa informazioni compromettenti per ottenere una giocatrice a basso costo',
            'base_cost': 40000,
            'success_rate': 0.65,
            'risk_level': 'alto',
            'effects': {'transfer_discount': 0.50, 'reputation_risk': -8}
        },
        'fake_injury': {
            'name': 'Simulare Infortunio',
            'description': 'Infortuna una giocatrice avversaria chiave (in modo "accidentale")',
            'base_cost': 35000,
            'success_rate': 0.70,
            'risk_level': 'alto',
            'effects': {'opponent_injury': True, 'reputation_risk': -12}
        },
        'launder_money': {
            'name': 'Riciclare Denaro',
            'description': 'Converti fondi underground in budget ufficiale (perdendo una percentuale)',
            'base_cost': 0,  # Basato su importo
            'success_rate': 0.90,
            'risk_level': 'medio',
            'effects': {'conversion_rate': 0.70, 'reputation_risk': -6}
        }
    }
    
    MAFIA_CONTACTS = {
        'camorra_boss': {
            'name': 'Don Salvatore "Il Napoletano"',
            'faction': 'Camorra',
            'specialty': 'intimidazione',
            'loyalty': 0,
            'cost_modifier': 0.90,  # 10% sconto
            'services': ['intimidate_opponent', 'fake_injury', 'bribe_referee']
        },
        'ndrangheta_connection': {
            'name': 'Donna Maria "La Calabrese"',
            'faction': '\'Ndrangheta',
            'specialty': 'corruzione',
            'loyalty': 0,
            'cost_modifier': 0.85,
            'services': ['bribe_referee', 'fix_match', 'blackmail_player']
        },
        'sacra_corona': {
            'name': 'Antonio "Il Pugliese"',
            'faction': 'Sacra Corona Unita',
            'specialty': 'doping',
            'loyalty': 0,
            'cost_modifier': 0.80,
            'services': ['doping', 'steal_tactics', 'launder_money']
        }
    }
    
    def __init__(self, db_manager):
        self.db = db_manager
    
    def execute_operation(self, operation_type: str, team_id: int, 
                         target_info: Optional[Dict] = None) -> Dict:
        """Esegue un'operazione underground"""
        
        if operation_type not in self.OPERATIONS:
            return {'success': False, 'message': 'Operazione non valida'}
        
        operation = self.OPERATIONS[operation_type]
        
        # Verifica fondi
        team = self.db.get_team(team_id)
        if team['underground_budget'] < operation['base_cost']:
            return {
                'success': False,
                'message': 'Fondi underground insufficienti',
                'required': operation['base_cost'],
                'available': team['underground_budget']
            }
        
        # Calcola successo
        success = random.random() < operation['success_rate']
        
        # Sottrai costo
        self.db.update_team_budget(team_id, -operation['base_cost'], underground=True)
        
        result = {
            'success': success,
            'operation': operation['name'],
            'cost': operation['base_cost'],
            'risk_level': operation['risk_level']
        }
        
        if success:
            result['message'] = f" {operation['name']} eseguita con successo!"
            result['effects'] = operation['effects']
            
            # Applica effetti specifici
            if operation_type == 'doping':
                self._apply_doping(team_id)
            elif operation_type == 'intimidate_opponent' and target_info:
                self._intimidate_opponent(target_info['team_id'])
            elif operation_type == 'launder_money' and target_info:
                self._launder_money(team_id, target_info['amount'])
            
            # Aggiungi notizia (se scoperto)
            if random.random() < 0.15:  # 15% possibilit di essere scoperti
                self._generate_scandal(team, operation)
                result['discovered'] = True
        else:
            result['message'] = f" {operation['name']} fallita!"
            result['discovered'] = True
            
            # Conseguenze del fallimento
            reputation_loss = operation['effects'].get('reputation_risk', 0) * 2
            self._update_reputation(team_id, reputation_loss)
            
            # Aggiungi scandalo
            self._generate_scandal(team, operation, failed=True)
        
        return result
    
    def _apply_doping(self, team_id: int):
        """Applica doping alle giocatrici"""
        players = self.db.get_team_players(team_id)
        
        conn = self.db.connect()
        cursor = conn.cursor()
        
        for player in players[:11]:  # Prime 11
            new_fitness = min(100, player['fitness'] + 20)
            cursor.execute("""
                UPDATE players SET fitness = ? WHERE id = ?
            """, (new_fitness, player['id']))
        
        conn.commit()
        conn.close()
    
    def _intimidate_opponent(self, target_team_id: int):
        """Intimidisce squadra avversaria"""
        players = self.db.get_team_players(target_team_id)
        
        conn = self.db.connect()
        cursor = conn.cursor()
        
        for player in players:
            morale_loss = random.randint(10, 20)
            new_morale = max(30, player['morale'] - morale_loss)
            cursor.execute("""
                UPDATE players SET morale = ? WHERE id = ?
            """, (new_morale, player['id']))
        
        conn.commit()
        conn.close()
    
    def _launder_money(self, team_id: int, amount: float):
        """Ricicla denaro underground in budget pulito"""
        # Rimuovi da underground budget
        self.db.update_team_budget(team_id, -amount, underground=True)
        
        # Aggiungi al budget normale (70% dell'importo)
        clean_amount = amount * 0.70
        self.db.update_team_budget(team_id, clean_amount, underground=False)
    
    def _update_reputation(self, team_id: int, change: int):
        """Aggiorna reputazione squadra"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        cursor.execute("""
            UPDATE teams 
            SET reputation = MAX(0, MIN(100, reputation + ?))
            WHERE id = ?
        """, (change, team_id))
        
        conn.commit()
        conn.close()
    
    def _generate_scandal(self, team: Dict, operation: Dict, failed: bool = False):
        """Genera notizia di scandalo"""
        if failed:
            title = f" SCANDALO! {team['name']} coinvolta in operazione illegale"
            content = f"Le autorit hanno scoperto un tentativo di {operation['name'].lower()} " \
                     f"da parte di {team['name']}. Sono in corso indagini."
        else:
            title = f" Sospetti su {team['name']}"
            content = f"Circolano voci su presunte attivit illegali legate a {team['name']}. " \
                     f"La societ smentisce categoricamente."
        
        self.db.add_news(title, content, 'scandal')
    
    def get_mafia_contact_info(self, contact_id: str) -> Optional[Dict]:
        """Ottieni informazioni su un contatto mafia"""
        return self.MAFIA_CONTACTS.get(contact_id)
    
    def increase_loyalty(self, contact_id: str, team_id: int, amount: float):
        """Aumenta lealt di un contatto (pagando)"""
        # TODO: Implementare sistema di salvataggio della loyalty nel DB
        pass
    
    def get_available_operations(self, team_id: int) -> List[Dict]:
        """Lista operazioni disponibili per la squadra"""
        team = self.db.get_team(team_id)
        
        operations_list = []
        for op_id, op_data in self.OPERATIONS.items():
            op_info = op_data.copy()
            op_info['id'] = op_id
            op_info['affordable'] = team['underground_budget'] >= op_data['base_cost']
            operations_list.append(op_info)
        
        return operations_list


class ReputationSystem:
    """Sistema gestione reputazione e conseguenze"""
    
    REPUTATION_LEVELS = {
        (90, 100): {'label': 'Impeccabile', 'effects': {'sponsor_bonus': 1.3, 'transfer_bonus': 1.2}},
        (70, 89): {'label': 'Buona', 'effects': {'sponsor_bonus': 1.1, 'transfer_bonus': 1.0}},
        (50, 69): {'label': 'Nella Media', 'effects': {'sponsor_bonus': 1.0, 'transfer_bonus': 1.0}},
        (30, 49): {'label': 'Dubbia', 'effects': {'sponsor_bonus': 0.8, 'transfer_bonus': 0.9}},
        (10, 29): {'label': 'Pessima', 'effects': {'sponsor_bonus': 0.5, 'transfer_bonus': 0.7}},
        (0, 9): {'label': 'Criminale', 'effects': {'sponsor_bonus': 0.2, 'transfer_bonus': 0.5}}
    }
    
    @staticmethod
    def get_reputation_level(reputation: int) -> Dict:
        """Ottieni livello reputazione e effetti"""
        for (min_rep, max_rep), level_data in ReputationSystem.REPUTATION_LEVELS.items():
            if min_rep <= reputation <= max_rep:
                return level_data
        
        return ReputationSystem.REPUTATION_LEVELS[(50, 69)]  # Default
    
    @staticmethod
    def check_investigation_risk(team_reputation: int, operations_count: int) -> float:
        """Calcola rischio di indagini delle autorit"""
        base_risk = 0.05  # 5% base
        
        # Aumenta con bassa reputazione
        reputation_factor = (100 - team_reputation) / 100
        
        # Aumenta con numero di operazioni
        operations_factor = min(operations_count * 0.05, 0.5)
        
        total_risk = min(base_risk + reputation_factor * 0.3 + operations_factor, 0.95)
        
        return total_risk
