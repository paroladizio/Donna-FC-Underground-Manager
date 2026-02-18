"""
DONNA FC: Underground Manager - Match Simulator v2
Simulazione partite con supporto modificatori allenatrice
"""

import random
import json
from typing import Dict, List, Tuple, Optional


class MatchSimulator:

    def __init__(self, home_team: Dict, away_team: Dict,
                 home_players: List[Dict], away_players: List[Dict],
                 home_coach_mods: Optional[Dict] = None,
                 away_coach_mods: Optional[Dict] = None):
        self.home_team    = home_team
        self.away_team    = away_team
        self.home_players = home_players
        self.away_players = away_players

        # Modificatori allenatrice (default = nessun bonus)
        self.home_mods = home_coach_mods or {}
        self.away_mods = away_coach_mods or {}

        self.home_score = 0
        self.away_score = 0
        self.events     = []

        # Calcola forza squadre (già influenzata dai modificatori)
        self.home_strength = self._calculate_team_strength(home_players, self.home_mods)
        self.away_strength = self._calculate_team_strength(away_players, self.away_mods)

        # Vantaggio campo
        self.home_advantage = 1.15

    def _calculate_team_strength(self, players: List[Dict], mods: Dict) -> float:
        """
        Calcola la forza della squadra.
        I modificatori dell'allenatrice aumentano attack_bonus e defense_bonus.
        """
        if not players:
            return 50.0

        best_11 = sorted(players, key=lambda p: p['overall'], reverse=True)[:11]

        # Applica fitness bonus da allenatrice
        fitness_bonus = mods.get('fitness_bonus', 0)

        total = 0
        for p in best_11:
            base         = p['overall']
            morale_mod   = (p.get('morale', 75) - 75) / 100
            effective_fitness = min(100, p.get('fitness', 100) + fitness_bonus)
            fitness_mod  = (effective_fitness - 100) / 200
            adjusted     = base * (1 + morale_mod + fitness_mod)
            total       += adjusted

        strength = total / 11

        # Applica bonus attacco/difesa dell'allenatrice
        attack_bonus  = mods.get('attack_bonus', 0)
        defense_bonus = mods.get('defense_bonus', 0)
        strength     += (attack_bonus + defense_bonus) / 2   # media semplificata

        return max(30.0, strength)

    def simulate(self) -> Tuple[int, int, str]:
        """Simula 90 minuti di partita, applicando i modificatori coach."""

        home_attack = self.home_strength * self.home_advantage
        away_attack = self.away_strength

        # Penalizza morale avversario se l'allenatrice ha 'mind_games' o 'intimidate'
        opponent_morale_pen = self.home_mods.get('opponent_morale_penalty', 0)
        away_attack         = max(20, away_attack - opponent_morale_pen * 0.3)
        # (e viceversa per l'away)
        home_opponent_pen   = self.away_mods.get('opponent_morale_penalty', 0)
        home_attack         = max(20, home_attack - home_opponent_pen * 0.3)

        total           = home_attack + away_attack
        base_goal_rate  = 0.03   # ~2-3 gol/partita in media

        # Bonus percentuale ai gol da abilità speciale allenatrice
        home_goal_pct   = self.home_mods.get('goal_bonus_pct', 0.0)
        away_goal_pct   = self.away_mods.get('goal_bonus_pct', 0.0)

        # Riduzione gol subiti (es. 'defensive_wall')
        home_concede_red = self.home_mods.get('goal_conceded_reduction', 0.0)
        away_concede_red = self.away_mods.get('goal_conceded_reduction', 0.0)

        home_goal_prob = (home_attack / total) * base_goal_rate * (1 + home_goal_pct) * (1 - away_concede_red)
        away_goal_prob = (away_attack / total) * base_goal_rate * (1 + away_goal_pct) * (1 - home_concede_red)

        for minute in range(1, 91):
            # Bonus ultimi 15 minuti (es. 'pressure_cooker')
            if minute > 75:
                late_home = self.home_mods.get('late_game_attack_bonus', 0) / 100
                late_away = self.away_mods.get('late_game_attack_bonus', 0) / 100
                home_goal_prob_eff = home_goal_prob * (1 + late_home)
                away_goal_prob_eff = away_goal_prob * (1 + late_away)
            else:
                home_goal_prob_eff = home_goal_prob
                away_goal_prob_eff = away_goal_prob

            if random.random() < home_goal_prob_eff:
                self._add_goal(minute, is_home=True)

            if random.random() < away_goal_prob_eff:
                self._add_goal(minute, is_home=False)

            # Altri eventi
            if random.random() < 0.02:
                self._add_random_event(minute)

        return self.home_score, self.away_score, json.dumps(self.events)

    def _add_goal(self, minute: int, is_home: bool):
        if is_home:
            self.home_score += 1
            scorer    = self._get_random_scorer(self.home_players)
            team_name = self.home_team['name']
        else:
            self.away_score += 1
            scorer    = self._get_random_scorer(self.away_players)
            team_name = self.away_team['name']

        self.events.append({
            'minute': minute,
            'type':   'goal',
            'team':   team_name,
            'player': f"{scorer['name']} {scorer['surname']}",
            'score':  f"{self.home_score}-{self.away_score}",
        })

    def _get_random_scorer(self, players: List[Dict]) -> Dict:
        weights = {'ST': 10, 'LW': 7, 'RW': 7, 'CAM': 5, 'CM': 3,
                   'CDM': 2, 'LB': 1, 'RB': 1, 'CB': 1, 'GK': 0.1}

        weighted = []
        for p in players:
            w = weights.get(p['position'], 1) * (p['shooting'] / 70)
            weighted.append((p, w))

        total = sum(w for _, w in weighted)
        r     = random.uniform(0, total)
        cum   = 0
        for p, w in weighted:
            cum += w
            if r <= cum:
                return p
        return players[0]

    def _add_random_event(self, minute: int):
        is_home   = random.choice([True, False])
        players   = self.home_players if is_home else self.away_players
        team_name = self.home_team['name'] if is_home else self.away_team['name']
        player    = random.choice(players)

        self.events.append({
            'minute': minute,
            'type':   random.choice(['yellow_card', 'corner', 'shot_on_target']),
            'team':   team_name,
            'player': f"{player['name']} {player['surname']}",
        })

    def get_match_summary(self) -> str:
        s  = f"\n{'='*60}\n"
        s += f"{self.home_team['name']} {self.home_score} - {self.away_score} {self.away_team['name']}\n"
        s += f"{'='*60}\n\n"
        for ev in self.events:
            m = ev['minute']
            if ev['type'] == 'goal':
                s += f"{m}'  ⚽ GOL! {ev['player']} ({ev['team']}) - {ev['score']}\n"
            elif ev['type'] == 'yellow_card':
                s += f"{m}'  🟨 Ammonizione: {ev['player']} ({ev['team']})\n"
            elif ev['type'] == 'corner':
                s += f"{m}'  📐 Corner: {ev['team']}\n"
            elif ev['type'] == 'shot_on_target':
                s += f"{m}'  🎯 Tiro in porta: {ev['player']} ({ev['team']})\n"
        s += f"\n{'='*60}\n"
        return s


class MatchEngine:

    def __init__(self, db_manager):
        self.db = db_manager

    def generate_season_fixtures(self, season: int, team_ids: List[int]):
        n = len(team_ids)
        if n % 2 == 1:
            team_ids.append(None)
            n += 1

        rounds              = n - 1
        matches_per_round   = n // 2
        schedule            = []

        for rn in range(1, rounds * 2 + 1):
            is_return  = rn > rounds
            base_round = rn if not is_return else rn - rounds
            round_matches = []

            for mn in range(matches_per_round):
                hi = (base_round - 1 - mn) % (n - 1)
                ai = (base_round - 1 + mn) % (n - 1)
                if mn == 0:
                    ai = n - 1
                home = team_ids[hi]
                away = team_ids[ai]
                if home is None or away is None:
                    continue
                if is_return:
                    home, away = away, home
                round_matches.append((home, away))

            schedule.append(round_matches)

        for rn, matches in enumerate(schedule, 1):
            for h, a in matches:
                self.db.create_match(season, rn, h, a)

        return len(schedule)

    def play_match(self, match_id: int,
                   home_coach_mods: Optional[Dict] = None,
                   away_coach_mods: Optional[Dict] = None) -> Dict:
        """
        Simula una singola partita.
        home_coach_mods / away_coach_mods: modificatori allenatrice (opzionali).
        """
        conn = self.db.connect()
        cur  = conn.cursor()
        cur.execute("""
            SELECT m.*, ht.name as home_name, at.name as away_name
            FROM matches m
            JOIN teams ht ON m.home_team_id = ht.id
            JOIN teams at ON m.away_team_id = at.id
            WHERE m.id = ?
        """, (match_id,))
        match_data = dict(cur.fetchone())
        conn.close()

        home_players = self.db.get_team_players(match_data['home_team_id'])
        away_players = self.db.get_team_players(match_data['away_team_id'])

        home_team = {'id': match_data['home_team_id'], 'name': match_data['home_name']}
        away_team = {'id': match_data['away_team_id'], 'name': match_data['away_name']}

        sim = MatchSimulator(
            home_team, away_team,
            home_players, away_players,
            home_coach_mods=home_coach_mods or {},
            away_coach_mods=away_coach_mods or {},
        )
        home_score, away_score, events_json = sim.simulate()

        self.db.update_match_result(match_id, home_score, away_score, events_json)

        # Calo fitness post-partita
        for p in home_players[:11] + away_players[:11]:
            loss       = random.randint(5, 15)
            new_fit    = max(50, p['fitness'] - loss)
            conn       = self.db.connect()
            cur        = conn.cursor()
            cur.execute("UPDATE players SET fitness=? WHERE id=?", (new_fit, p['id']))
            conn.commit()
            conn.close()

        return {
            'match_id':   match_id,
            'home_team':  home_team['name'],
            'away_team':  away_team['name'],
            'home_score': home_score,
            'away_score': away_score,
            'events':     json.loads(events_json),
            'summary':    sim.get_match_summary(),
        }

    def play_round(self, season: int, round_num: int) -> List[Dict]:
        conn = self.db.connect()
        cur  = conn.cursor()
        cur.execute("""
            SELECT id FROM matches
            WHERE season=? AND round=? AND played=0
        """, (season, round_num))
        ids = [r[0] for r in cur.fetchall()]
        conn.close()
        return [self.play_match(mid) for mid in ids]
