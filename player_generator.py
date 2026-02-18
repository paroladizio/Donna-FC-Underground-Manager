"""
DONNA FC: Underground Manager - Player Generator v2
Usa i file Nomi.txt e Cognomi.txt per generare nomi realistici italiani
"""

import random
import os
from typing import Dict, List

class PlayerGenerator:

    _NOMI = None
    _COGNOMI = None

    @classmethod
    def _load_names(cls):
        if cls._NOMI is not None:
            return
        base = os.path.dirname(os.path.abspath(__file__))
        try:
            nomi_path = os.path.join(base, 'Nomi.txt')
            cls._NOMI = [n.strip() for n in open(nomi_path, encoding='utf-8').read().splitlines() if n.strip()]
        except Exception:
            cls._NOMI = ['Sofia','Giulia','Aurora','Alice','Emma','Giorgia','Martina','Sara',
                         'Francesca','Alessia','Elisa','Valentina','Federica','Silvia','Claudia']
        try:
            cog_path = os.path.join(base, 'Cognomi.txt')
            raw = [n.strip() for n in open(cog_path, encoding='utf-8').read().splitlines() if n.strip()]
            cls._COGNOMI = [c for c in raw if len(c) < 30 and c.replace(' ','').replace("'",'').replace('-','').isalpha()]
        except Exception:
            cls._COGNOMI = ['Rossi','Russo','Ferrari','Bianchi','Romano','Colombo','Ricci',
                            'Marino','Greco','Bruno','Gallo','Conti','De Luca','Costa']

    @classmethod
    def random_name(cls):
        cls._load_names()
        return random.choice(cls._NOMI), random.choice(cls._COGNOMI)

    POSITIONS = ['GK', 'LB', 'CB', 'CB', 'RB', 'CDM', 'CM', 'CM', 'CAM', 'LW', 'RW', 'ST']

    @staticmethod
    def generate_player(position=None, overall_range=(55, 85)):
        PlayerGenerator._load_names()
        if not position:
            position = random.choice(PlayerGenerator.POSITIONS)
        name, surname = PlayerGenerator.random_name()
        age = max(18, min(35, int(random.gauss(25, 4))))
        base_overall = random.randint(overall_range[0], overall_range[1])
        age_mod = -3 if age < 23 else (-(age - 30) * 2 if age > 30 else 0)
        overall = max(40, min(99, base_overall + age_mod))
        stats = PlayerGenerator._generate_stats_for_position(position, overall)
        base_value = 50000 * (1.15 ** (overall - 60))
        age_val = 1.2 if age < 24 else (0.7 if age > 29 else 1.0)
        value = int(base_value * age_val)
        return {
            'name': name, 'surname': surname, 'age': age,
            'nationality': 'ITA', 'position': position, 'overall': overall,
            'pace': stats['pace'], 'shooting': stats['shooting'],
            'passing': stats['passing'], 'dribbling': stats['dribbling'],
            'defending': stats['defending'], 'physical': stats['physical'],
            'value': value, 'wage': int(value * 0.05),
            'morale': random.randint(65, 85), 'fitness': random.randint(85, 100)
        }

    @staticmethod
    def _generate_stats_for_position(position, overall):
        v = 8
        s = {k: overall for k in ['pace','shooting','passing','dribbling','defending','physical']}
        if position == 'GK':
            s['defending'] = min(99, overall + random.randint(5, 15))
            s['physical']  = min(99, overall + random.randint(3, 10))
            s['pace']      = max(40, overall - random.randint(10, 20))
            s['shooting']  = max(40, overall - random.randint(15, 25))
            s['dribbling'] = max(40, overall - random.randint(10, 20))
            s['passing']   = max(50, overall - random.randint(5, 15))
        elif position in ['CB','LB','RB']:
            s['defending'] = min(99, overall + random.randint(5, 12))
            s['physical']  = min(99, overall + random.randint(3, 10))
            s['pace'] = overall + random.randint(-5, 8)
            s['passing'] = overall + random.randint(-8, 5)
            s['shooting'] = max(40, overall - random.randint(10, 20))
            s['dribbling'] = overall + random.randint(-8, 3)
        elif position in ['CDM','CM']:
            s['passing']   = min(99, overall + random.randint(3, 10))
            s['physical']  = overall + random.randint(-3, 8)
            s['defending'] = overall + random.randint(-5, 10)
            s['pace']      = overall + random.randint(-8, 5)
            s['dribbling'] = overall + random.randint(-5, 8)
            s['shooting']  = overall + random.randint(-10, 5)
        elif position == 'CAM':
            s['passing']   = min(99, overall + random.randint(5, 12))
            s['dribbling'] = min(99, overall + random.randint(5, 12))
            s['shooting']  = overall + random.randint(-3, 10)
            s['pace']      = overall + random.randint(-5, 8)
            s['physical']  = overall + random.randint(-10, 3)
            s['defending'] = max(40, overall - random.randint(10, 20))
        elif position in ['LW','RW']:
            s['pace']      = min(99, overall + random.randint(5, 15))
            s['dribbling'] = min(99, overall + random.randint(5, 12))
            s['shooting']  = overall + random.randint(-3, 10)
            s['passing']   = overall + random.randint(-5, 8)
            s['physical']  = overall + random.randint(-10, 5)
            s['defending'] = max(40, overall - random.randint(15, 25))
        elif position == 'ST':
            s['shooting']  = min(99, overall + random.randint(8, 15))
            s['physical']  = overall + random.randint(-3, 10)
            s['pace']      = overall + random.randint(-5, 10)
            s['dribbling'] = overall + random.randint(-5, 8)
            s['passing']   = overall + random.randint(-10, 5)
            s['defending'] = max(40, overall - random.randint(15, 25))
        for k in s:
            s[k] = max(40, min(99, s[k] + random.randint(-v//2, v//2)))
        return s

    @staticmethod
    def generate_team_squad(team_quality='average'):
        quality_ranges = {
            'elite': (75, 88), 'good': (68, 80), 'average': (60, 73),
            'weak': (52, 65), 'poor': (45, 58)
        }
        overall_range = quality_ranges.get(team_quality, quality_ranges['average'])
        composition = [('GK',3),('LB',2),('CB',4),('RB',2),('CDM',2),
                       ('CM',3),('CAM',2),('LW',2),('RW',2),('ST',3)]
        squad = []
        for pos, count in composition:
            for _ in range(count):
                squad.append(PlayerGenerator.generate_player(position=pos, overall_range=overall_range))
        return squad
