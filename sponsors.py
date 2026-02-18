"""
DONNA FC: Underground Manager - Sponsor System
Sistema sponsor underground assurdi e divertenti
"""

import random
from typing import Dict, List

class SponsorSystem:
    
    # Sponsor divisi per livello reputazione
    SPONSORS = {
        'legitimate': [
            {
                'name': 'Nike Women Football',
                'type': 'sportswear',
                'payment': 50000,
                'reputation_required': 70,
                'description': 'Il colosso dello sportswear. Pulito e professionale.'
            },
            {
                'name': 'Barilla Pasta',
                'type': 'food',
                'payment': 45000,
                'reputation_required': 65,
                'description': 'Dove c\' Barilla c\' casa. Sponsor rispettabile.'
            },
            {
                'name': 'Lavazza Caff',
                'type': 'beverage',
                'payment': 40000,
                'reputation_required': 60,
                'description': 'Il caff italiano per eccellenza.'
            }
        ],
        'questionable': [
            {
                'name': 'Pizzeria Da Salvatore (Camorra)',
                'type': 'restaurant',
                'payment': 35000,
                'reputation_required': 50,
                'reputation_loss': -2,
                'description': 'Ottima pizza... domande sospette sul retro.'
            },
            {
                'name': 'Slot Paradise',
                'type': 'gambling',
                'payment': 55000,
                'reputation_required': 45,
                'reputation_loss': -3,
                'description': 'Sala slot. I soldi sono buoni, ma la fonte...dubbia.'
            },
            {
                'name': 'Autolavaggio Express (Riciclaggio)',
                'type': 'carwash',
                'payment': 48000,
                'reputation_required': 40,
                'reputation_loss': -4,
                'description': 'Lavano auto e...conti bancari.'
            },
            {
                'name': 'Trash & Glory - Centro Recupero Materiali',
                'type': 'recycling',
                'payment': 42000,
                'reputation_required': 38,
                'reputation_loss': -3,
                'description': '"Recuperiamo" materiali di vario tipo. Non fate domande.'
            }
        ],
        'underground': [
            {
                'name': 'Crypto Pump & Dump Ltd',
                'type': 'crypto',
                'payment': 75000,
                'reputation_required': 35,
                'reputation_loss': -5,
                'description': 'Exchange di criptovalute. Schema Ponzi garantito al 90%.'
            },
            {
                'name': 'Clinica Estetica Dr. Botox (Sostanze Proibite)',
                'type': 'medical',
                'payment': 65000,
                'reputation_required': 30,
                'reputation_loss': -6,
                'description': 'Bellezza e... performance migliorate. Discrezione massima.'
            },
            {
                'name': 'Import-Export "Lo Zio" (Contrabbando)',
                'type': 'import',
                'payment': 80000,
                'reputation_required': 25,
                'reputation_loss': -7,
                'description': 'Importiamo tutto. Legalmente? Chi lo sa.'
            },
            {
                'name': 'Agenzia Scommesse "Partita Truccata"',
                'type': 'betting',
                'payment': 90000,
                'reputation_required': 20,
                'reputation_loss': -8,
                'description': 'Le quote le decidiamo noi. Letteralmente.'
            },
            {
                'name': 'Nightclub "La Mala Vita"',
                'type': 'nightclub',
                'payment': 70000,
                'reputation_required': 28,
                'reputation_loss': -6,
                'description': 'Il locale dove si fanno affari. Di notte. Al buio.'
            }
        ],
        'criminal': [
            {
                'name': '\'Ndrangheta Calabria Official',
                'type': 'mafia',
                'payment': 150000,
                'reputation_required': 15,
                'reputation_loss': -15,
                'description': ' Sponsor ufficiale della \'Ndrangheta. Non potete rifiutare.'
            },
            {
                'name': 'Sacra Corona Unita - Divisione Sport',
                'type': 'mafia',
                'payment': 140000,
                'reputation_required': 12,
                'reputation_loss': -14,
                'description': ' Quando la mafia sponsorizza lo sport. Male. Molto male.'
            },
            {
                'name': 'Camorra Napoli FC Supporters',
                'type': 'mafia',
                'payment': 160000,
                'reputation_required': 10,
                'reputation_loss': -16,
                'description': ' "Ti facciamo un\'offerta che non puoi rifiutare." Cit.'
            },
            {
                'name': 'Traffico Internazionale S.p.A.',
                'type': 'trafficking',
                'payment': 200000,
                'reputation_required': 5,
                'reputation_loss': -20,
                'description': ' Non chiedete cosa traffichiamo. Sul serio. NON chiedete.'
            }
        ],
        'absurd': [
            {
                'name': 'OnlyFans Calciatrici Premium 18+',
                'type': 'adult',
                'payment': 85000,
                'reputation_required': 22,
                'reputation_loss': -10,
                'description': ' "Contenuti esclusivi dopo ogni vittoria." No comment.'
            },
            {
                'name': 'Chiesa della Scientologia Sportiva',
                'type': 'cult',
                'payment': 95000,
                'reputation_required': 18,
                'reputation_loss': -12,
                'description': ' "Raggiungi il OT-VIII del calcio." Aiuto.'
            },
            {
                'name': 'TikTok Sfide Pericolose Challenge',
                'type': 'social',
                'payment': 60000,
                'reputation_required': 35,
                'reputation_loss': -5,
                'description': ' "Fai goal bendati per 1M views!" Darwin Awards incoming.'
            },
            {
                'name': 'MLM Herbalife Calcio',
                'type': 'mlm',
                'payment': 55000,
                'reputation_required': 32,
                'reputation_loss': -4,
                'description': ' "Diventa la tua #BossBabe del calcio!" Schema piramidale certified.'
            },
            {
                'name': 'Escort VIP "Goal & Relax"',
                'type': 'escort',
                'payment': 110000,
                'reputation_required': 15,
                'reputation_loss': -13,
                'description': ' "Servizi premium per celebrazioni post-partita." Wow.'
            },
            {
                'name': 'Canapa Light Store "High Performance"',
                'type': 'cannabis',
                'payment': 68000,
                'reputation_required': 30,
                'reputation_loss': -7,
                'description': ' "Relax naturale per atlete." *wink wink*'
            }
        ]
    }
    
    def __init__(self, db_manager):
        self.db = db_manager
    
    def get_available_sponsors(self, team_reputation: int) -> List[Dict]:
        """Lista sponsor disponibili in base a reputazione"""
        available = []
        
        for category, sponsors in self.SPONSORS.items():
            for sponsor in sponsors:
                if team_reputation >= sponsor['reputation_required']:
                    sponsor_copy = sponsor.copy()
                    sponsor_copy['category'] = category
                    available.append(sponsor_copy)
        
        return available
    
    def sign_sponsor(self, team_id: int, sponsor_name: str) -> Dict:
        """Firma contratto con sponsor"""
        team = self.db.get_team(team_id)
        
        # Trova sponsor
        sponsor = None
        for category, sponsors in self.SPONSORS.items():
            for s in sponsors:
                if s['name'] == sponsor_name:
                    sponsor = s.copy()
                    sponsor['category'] = category
                    break
            if sponsor:
                break
        
        if not sponsor:
            return {'success': False, 'message': 'Sponsor non trovato'}
        
        # Verifica reputazione
        if team['reputation'] < sponsor['reputation_required']:
            return {
                'success': False,
                'message': f"Reputazione insufficiente! Servono {sponsor['reputation_required']} punti."
            }
        
        conn = self.db.connect()
        cursor = conn.cursor()
        
        # Crea tabella sponsor se non esiste
        try:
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
        except:
            pass
        
        game_state = self.db.get_game_state()
        current_week = game_state['total_weeks'] if game_state else 0
        
        # Disattiva sponsor precedente
        cursor.execute("""
            UPDATE team_sponsors 
            SET active = 0 
            WHERE team_id = ? AND active = 1
        """, (team_id,))
        
        # Firma nuovo sponsor
        cursor.execute("""
            INSERT INTO team_sponsors (team_id, sponsor_name, sponsor_type, 
                                      payment_per_week, signed_week)
            VALUES (?, ?, ?, ?, ?)
        """, (team_id, sponsor['name'], sponsor['type'], 
              sponsor['payment'], current_week))
        
        # Aggiungi primo pagamento
        self.db.update_team_budget(team_id, sponsor['payment'])
        
        # Penalit reputazione se presente
        if 'reputation_loss' in sponsor:
            cursor.execute("""
                UPDATE teams 
                SET reputation = MAX(0, reputation + ?)
                WHERE id = ?
            """, (sponsor['reputation_loss'], team_id))
        
        conn.commit()
        conn.close()
        
        # Notizia
        emoji = '' if sponsor['category'] == 'legitimate' else '' if sponsor['category'] == 'underground' else ''
        
        self.db.add_news(
            f"{emoji} NUOVO SPONSOR! {sponsor['name']}",
            f"La squadra ha firmato con {sponsor['name']}. "
            f"Pagamento: {sponsor['payment']:,.0f}/settimana. {sponsor['description']}",
            'sponsor'
        )
        
        return {
            'success': True,
            'message': f" Contratto firmato con {sponsor['name']}!",
            'sponsor': sponsor,
            'first_payment': sponsor['payment']
        }
    
    def pay_weekly_sponsorship(self, team_id: int):
        """Pagamento settimanale sponsor"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                SELECT * FROM team_sponsors 
                WHERE team_id = ? AND active = 1
            """, (team_id,))
            
            sponsor = cursor.fetchone()
            
            if sponsor:
                payment = sponsor['payment_per_week']
                self.db.update_team_budget(team_id, payment)
                
                # Ogni tanto una notizia
                if random.random() < 0.15:
                    self.db.add_news(
                        f" Pagamento Sponsor",
                        f"Ricevuti {payment:,.0f} da {sponsor['sponsor_name']}.",
                        'finance'
                    )
        except:
            pass
        
        conn.close()
    
    def get_current_sponsor(self, team_id: int) -> Dict:
        """Sponsor attuale della squadra"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                SELECT * FROM team_sponsors 
                WHERE team_id = ? AND active = 1
            """, (team_id,))
            
            sponsor = cursor.fetchone()
            
            if sponsor:
                result = dict(sponsor)
            else:
                result = None
        except:
            result = None
        
        conn.close()
        return result
    
    def cancel_sponsor(self, team_id: int) -> Dict:
        """Annulla contratto sponsor"""
        conn = self.db.connect()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                UPDATE team_sponsors 
                SET active = 0 
                WHERE team_id = ? AND active = 1
            """, (team_id,))
            
            conn.commit()
            
            self.db.add_news(
                " Contratto Sponsor Annullato",
                "Il contratto di sponsorizzazione  stato rescisso.",
                'sponsor'
            )
            
            success = True
        except:
            success = False
        
        conn.close()
        
        return {
            'success': success,
            'message': ' Contratto annullato' if success else ' Errore'
        }
