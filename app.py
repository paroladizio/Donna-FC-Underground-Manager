"""DONNA FC - Flask Server v4 (con Sistema Allenatrici)"""
from flask import Flask, jsonify, request, send_from_directory
import os, sys, traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from game_engine import GameEngine

app    = Flask(__name__, static_folder='.')
engine = GameEngine('donna_fc.db')

# ── Pagine statiche ───────────────────────────────────────────

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/<path:filename>')
def static_files(filename):
    return send_from_directory('.', filename)

# ── Nuovo gioco ───────────────────────────────────────────────

@app.route('/api/new-game', methods=['POST'])
def new_game():
    try:
        global engine
        if os.path.exists('donna_fc.db'):
            os.remove('donna_fc.db')
        engine = GameEngine('donna_fc.db')
        data   = request.json or {}
        result = engine.initialize_new_game(
            data.get('team_name', 'FC Underground Queens'),
            data.get('difficulty', 'normal')
        )
        return jsonify({'success': True, 'data': result})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e), 'trace': traceback.format_exc()}), 500

# ── Dashboard ─────────────────────────────────────────────────

@app.route('/api/dashboard')
def dashboard():
    try:
        data = engine.get_dashboard_data()
        if not data:
            return jsonify({'success': False, 'message': 'Gioco non inizializzato'}), 400
        return jsonify({'success': True, 'data': data})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

# ── Rosa ──────────────────────────────────────────────────────

@app.route('/api/squad')
def squad():
    try:
        return jsonify({'success': True, 'data': engine.get_team_squad()})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

# ── Classifiche ───────────────────────────────────────────────

@app.route('/api/standings')
def standings():
    try:
        serie = request.args.get('serie')
        if serie:
            gs   = engine.db.get_game_state()
            data = engine.league_manager.get_serie_standings(serie, gs['current_season'])
        else:
            data = engine.get_standings_full()
        return jsonify({'success': True, 'data': data})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

# ── Partita ───────────────────────────────────────────────────

@app.route('/api/next-match', methods=['POST'])
def next_match():
    try:
        result = engine.advance_to_next_match()
        return jsonify({'success': True, 'data': result})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e), 'trace': traceback.format_exc()}), 500

# ── Underground ───────────────────────────────────────────────

@app.route('/api/underground/operations')
def underground_ops():
    try:
        return jsonify({'success': True, 'data': engine.get_underground_menu()})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/underground/execute', methods=['POST'])
def underground_exec():
    try:
        data   = request.json or {}
        result = engine.execute_underground_operation(data.get('operation_type'))
        return jsonify({'success': True, 'data': result})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

# ── News ──────────────────────────────────────────────────────

@app.route('/api/news')
def news():
    try:
        return jsonify({'success': True, 'data': engine.db.get_recent_news(50)})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

# ── Mercato giocatrici ────────────────────────────────────────

@app.route('/api/market/available')
def market_available():
    try:
        return jsonify({'success': True, 'data': engine.transfer_market.get_available_players(30)})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/market/buy', methods=['POST'])
def market_buy():
    try:
        data   = request.json or {}
        gs     = engine.db.get_game_state()
        result = engine.transfer_market.make_offer(
            data['player_id'], gs['player_team_id'], data['offer_amount']
        )
        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/market/sell', methods=['POST'])
def market_sell():
    try:
        data   = request.json or {}
        result = engine.transfer_market.sell_player(data['player_id'], data['asking_price'])
        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

# ── Sponsor ───────────────────────────────────────────────────

@app.route('/api/sponsors/available')
def sponsors_available():
    try:
        gs   = engine.db.get_game_state()
        team = engine.db.get_team(gs['player_team_id'])
        return jsonify({'success': True, 'data': {
            'available': engine.sponsor_system.get_available_sponsors(team['reputation']),
            'current':   engine.sponsor_system.get_current_sponsor(gs['player_team_id'])
        }})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/sponsors/sign', methods=['POST'])
def sponsor_sign():
    try:
        data = request.json or {}
        gs   = engine.db.get_game_state()
        return jsonify(engine.sponsor_system.sign_sponsor(gs['player_team_id'], data['sponsor_name']))
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/sponsors/cancel', methods=['POST'])
def sponsor_cancel():
    try:
        gs = engine.db.get_game_state()
        return jsonify(engine.sponsor_system.cancel_sponsor(gs['player_team_id']))
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

# ── Allenamenti ───────────────────────────────────────────────

@app.route('/api/training/types')
def training_types():
    try:
        return jsonify({'success': True, 'data': engine.training_system.TRAINING_TYPES})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/training/assign', methods=['POST'])
def training_assign():
    try:
        data   = request.json or {}
        gs     = engine.db.get_game_state()
        result = engine.training_system.assign_training(
            data['player_id'], data['training_type'], gs['player_team_id']
        )
        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

# ── Tattiche ──────────────────────────────────────────────────

@app.route('/api/tactics')
def tactics_get():
    try:
        gs   = engine.db.get_game_state()
        conn = engine.db.connect()
        cur  = conn.cursor()
        try:
            cur.execute("SELECT * FROM team_tactics WHERE team_id=?", (gs['player_team_id'],))
            row     = cur.fetchone()
            current = dict(row) if row else {'formation': '4-4-2', 'mentality': 'balanced'}
        except Exception:
            current = {'formation': '4-4-2', 'mentality': 'balanced'}
        conn.close()
        return jsonify({'success': True, 'data': {
            'formations':  engine.tactics_system.FORMATIONS,
            'mentalities': engine.tactics_system.MENTALITY,
            'current':     current
        }})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/tactics/set-formation', methods=['POST'])
def tactics_set():
    try:
        data   = request.json or {}
        gs     = engine.db.get_game_state()
        result = engine.tactics_system.set_formation(gs['player_team_id'], data['formation'])
        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

# ── Squadre (elenco / rosa) ───────────────────────────────────

@app.route('/api/teams/all')
def teams_all():
    try:
        teams = engine.db.get_all_teams()
        gs    = engine.db.get_game_state()
        if gs:
            for t in teams:
                t['is_player_team'] = (t['id'] == gs['player_team_id'])
        return jsonify({'success': True, 'data': teams})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/teams/<int:team_id>/squad')
def team_squad(team_id):
    try:
        return jsonify({'success': True, 'data': {
            'team':    engine.db.get_team(team_id),
            'players': engine.db.get_team_players(team_id)
        }})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

# ── Coppa ─────────────────────────────────────────────────────

@app.route('/api/coppa')
def coppa():
    try:
        return jsonify({'success': True, 'data': engine.get_coppa_status()})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

# ═════════════════════════════════════════════════════════════
#  ENDPOINT ALLENATRICI
# ═════════════════════════════════════════════════════════════

@app.route('/api/coach/my')
def my_coach():
    """Scheda completa dell'allenatrice della tua squadra."""
    try:
        coach = engine.get_my_coach()
        return jsonify({'success': True, 'data': coach})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/coach/<int:coach_id>')
def coach_profile(coach_id):
    """Scheda completa di qualsiasi allenatrice (anche rivale)."""
    try:
        coach = engine.get_coach_profile(coach_id)
        if not coach:
            return jsonify({'success': False, 'message': 'Allenatrice non trovata'}), 404
        return jsonify({'success': True, 'data': coach})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/coach/market')
def coach_market():
    """Lista allenatrici disponibili sul mercato."""
    try:
        coaches = engine.get_coaches_market()
        return jsonify({'success': True, 'data': coaches})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/coach/hire', methods=['POST'])
def coach_hire():
    """Ingaggia un'allenatrice dal mercato."""
    try:
        data      = request.json or {}
        coach_id  = data.get('coach_id')
        if not coach_id:
            return jsonify({'success': False, 'message': 'coach_id mancante'}), 400
        result = engine.hire_coach(int(coach_id))
        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/coach/fire', methods=['POST'])
def coach_fire():
    """Licenzia l'allenatrice attuale (con buonuscita)."""
    try:
        result = engine.fire_coach()
        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/coach/ranking')
def coach_ranking():
    """Classifica globale delle allenatrici della stagione."""
    try:
        ranking = engine.get_coaches_ranking()
        return jsonify({'success': True, 'data': ranking})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/coach/abilities')
def coach_abilities():
    """Elenco completo di tutte le abilità speciali disponibili."""
    try:
        from coaches import COACH_ABILITIES
        return jsonify({'success': True, 'data': COACH_ABILITIES})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


# ── Avvio server ──────────────────────────────────────────────

if __name__ == '__main__':
    print("=" * 55)
    print("  DONNA FC: Underground Manager v4")
    print("  4 Serie + Coppa Nazionale + Sistema Allenatrici")
    print("=" * 55)
    print("  Server avviato! Apri: http://localhost:5000")
    print("  Per fermare: Ctrl+C")
    print("=" * 55)
    app.run(debug=False, port=5000)
