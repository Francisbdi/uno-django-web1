import random
from collections import Counter

COLORS = [
    ('red', 'Vermelho'),
    ('blue', 'Azul'),
    ('green', 'Verde'),
    ('yellow', 'Amarelo'),
]

COLOR_NAMES = dict(COLORS)
VALID_COLORS = set(COLOR_NAMES.keys())

ACTION_TYPES = [
    ('skip', '⊘', 'Pular Vez'),
    ('reverse', '⇄', 'Inverter'),
    ('draw2', '+2', 'Comprar +2'),
]

WILD_TYPES = [
    ('wild', '✦', 'Coringa', 'Coringa'),
    ('wild_draw4', '+4', 'Coringa +4', 'Coringa +4'),
]


def create_deck():
    """
    Cria o baralho oficial completo de UNO com 108 cartas:
    - Para cada uma das 4 cores (Vermelho, Azul, Verde, Amarelo):
      - 1 carta de número 0
      - 2 cartas de cada número de 1 a 9
      - 2 cartas de Pular Vez (skip)
      - 2 cartas de Inverter (reverse)
      - 2 cartas de Comprar 2 (draw2)
    - Cartas Especiais Coringa (pretas):
      - 4 cartas Coringa (Troca de Cor / wild)
      - 4 cartas Coringa +4 (Comprar 4 e Trocar de Cor / wild_draw4)
    """
    deck = []
    card_seq = 1

    for color_code, color_name in COLORS:
        # Uma carta '0' por cor
        deck.append({
            'id': f'{color_code}_0_{card_seq}',
            'color': color_code,
            'color_name': color_name,
            'value': '0',
            'label': '0',
            'action_title': 'Número 0',
            'display_name': f'0 {color_name}',
            'type': 'number',
        })
        card_seq += 1

        # Duas cartas de 1 a 9 por cor
        for num in range(1, 10):
            for _ in range(2):
                deck.append({
                    'id': f'{color_code}_{num}_{card_seq}',
                    'color': color_code,
                    'color_name': color_name,
                    'value': str(num),
                    'label': str(num),
                    'action_title': f'Número {num}',
                    'display_name': f'{num} {color_name}',
                    'type': 'number',
                })
                card_seq += 1

        # Duas cartas de cada ação básica por cor
        for action_code, symbol, action_title in ACTION_TYPES:
            for _ in range(2):
                deck.append({
                    'id': f'{color_code}_{action_code}_{card_seq}',
                    'color': color_code,
                    'color_name': color_name,
                    'value': action_code,
                    'label': symbol,
                    'action_title': action_title,
                    'display_name': f'{action_title} {color_name}',
                    'type': 'action',
                })
                card_seq += 1

    # 4 cartas Coringa e 4 cartas Coringa +4
    for wild_code, symbol, action_title, display_name in WILD_TYPES:
        for _ in range(4):
            deck.append({
                'id': f'{wild_code}_{card_seq}',
                'color': 'wild',
                'color_name': 'Coringa',
                'value': wild_code,
                'label': symbol,
                'action_title': action_title,
                'display_name': display_name,
                'type': 'wild',
            })
            card_seq += 1

    random.shuffle(deck)
    return deck


def get_active_color(state):
    """Retorna a cor ativa atual da mesa com fallback seguro para sessões antigas."""
    color = state.get('current_color')
    if color in VALID_COLORS:
        return color
    top_card = state['discard_pile'][-1]
    if top_card.get('color') in VALID_COLORS:
        return top_card['color']
    return 'red'


def is_card_playable(card, top_card, active_color=None):
    """
    Verifica se uma carta pode ser jogada sobre a carta do topo do descarte.
    Regras:
    - Coringa (wild) e Coringa +4 (wild_draw4) podem ser jogados sobre qualquer carta.
    - Cartas coloridas devem combinar com a cor ativa da mesa OU com o número/símbolo do topo.
    """
    if not card or not top_card:
        return False
    if card.get('type') == 'wild' or card.get('color') == 'wild':
        return True
    effective_color = active_color if active_color in VALID_COLORS else top_card.get('color')
    return card['color'] == effective_color or card['value'] == top_card['value']


def init_game_state():
    """
    Inicializa uma nova partida de UNO 1v1 (Jogador vs Computador).
    Cada jogador começa com 7 cartas e 1 carta numérica colorida inicia o monte de descarte.
    """
    deck = create_deck()
    player_hand = [deck.pop() for _ in range(7)]
    bot_hand = [deck.pop() for _ in range(7)]

    # Garante que a primeira carta da mesa seja sempre numérica colorida (nunca ação, Coringa ou +4)
    top_card = deck.pop()
    while top_card['type'] != 'number':
        deck.insert(0, top_card)
        random.shuffle(deck)
        top_card = deck.pop()

    discard_pile = [top_card]

    return {
        'deck': deck,
        'discard_pile': discard_pile,
        'current_color': top_card['color'],
        'player_hand': player_hand,
        'bot_hand': bot_hand,
        'turn': 'player',
        'turn_count': 1,
        'status': 'playing',
        'winner': None,
        'has_drawn_this_turn': False,
        'saved_to_db': False,
        'message': f"Partida iniciada! Carta na mesa: {top_card['display_name']}. Sua vez!",
        'log': [
            "Partida iniciada! Baralho oficial de 108 cartas (com Coringa e +4).",
            f"Carta inicial na mesa: {top_card['display_name']}.",
        ],
    }


def append_log(state, text):
    """Adiciona uma mensagem ao histórico recente da partida (mantendo as últimas 25 entradas)."""
    state.setdefault('log', []).append(text)
    if len(state['log']) > 25:
        state['log'] = state['log'][-25:]


def draw_cards_from_deck(state, count=1):
    """
    Compra `count` cartas do monte. Se o monte acabar, reembaralha o descarte
    (mantendo apenas a carta do topo na mesa).
    """
    drawn = []
    for _ in range(count):
        if not state['deck']:
            if len(state['discard_pile']) > 1:
                top_card = state['discard_pile'][-1]
                recycled = state['discard_pile'][:-1]
                random.shuffle(recycled)
                state['deck'] = recycled
                state['discard_pile'] = [top_card]
                append_log(state, '🔄 O monte de compra acabou! A pilha de descarte foi reembaralhada.')
            else:
                # Caso extremo onde quase todas as cartas estão nas mãos
                state['deck'] = create_deck()
        drawn.append(state['deck'].pop())
    return drawn


def choose_best_bot_color(bot_hand):
    """
    Escolhe automaticamente a cor que o Bot possui em maior quantidade na mão atual.
    Caso o Bot só tenha cartas Coringa ou a mão esteja vazia, escolhe uma cor aleatória.
    """
    colored_cards = [c['color'] for c in bot_hand if c['color'] in VALID_COLORS]
    if not colored_cards:
        return random.choice(list(VALID_COLORS))

    counts = Counter(colored_cards)
    max_count = max(counts.values())
    best_colors = [color for color, qty in counts.items() if qty == max_count]
    return random.choice(best_colors)


def choose_best_bot_card(playable_cards, bot_hand, player_card_count):
    """
    IA do Bot: escolhe estrategicamente a melhor carta dentre as jogáveis.
    Prioridades:
    1. Se o jogador estiver prestes a vencer (<= 2 cartas), prioriza Coringa +4 e +2 para travá-lo.
    2. Prioriza cartas de ação coloridas (+2, Pular, Inverter) pois no 1v1 garantem jogar novamente.
    3. Prefere guardar Coringa e +4 para quando não houver carta da cor/número da mesa
       (exceto quando precisa usar +4 defensivamente).
    4. Entre cartas numéricas, prioriza a cor predominante na mão e números mais altos.
    """
    color_counts = Counter(c['color'] for c in bot_hand if c['color'] in VALID_COLORS)

    def card_score(card):
        val = card['value']

        if val == 'wild_draw4':
            # Usa +4 estrategicamente se o jogador estiver com <= 2 cartas; caso contrário guarda para emergência
            return 65 if player_card_count <= 2 else 6

        if val == 'wild':
            # Guarda o Coringa simples para quando não houver cartas coloridas compatíveis
            return 3

        score = 12 + color_counts[card['color']] * 5

        if val == 'draw2':
            score += 48 if player_card_count <= 3 else 26
        elif val in ('skip', 'reverse'):
            score += 38 if player_card_count <= 3 else 20
        else:
            score += int(val)
        return score

    return max(playable_cards, key=card_score)


def make_step_snapshot(state, actor, action, description, card=None):
    """
    Cria um snapshot do estado para animação passo a passo no frontend.
    """
    top_card = state['discard_pile'][-1]
    current_color = get_active_color(state)
    return {
        'actor': actor,
        'action': action,
        'description': description,
        'card': card,
        'top_card': top_card,
        'current_color': current_color,
        'current_color_name': COLOR_NAMES[current_color],
        'bot_card_count': len(state['bot_hand']),
        'player_card_count': len(state['player_hand']),
        'player_hand_snapshot': [dict(c) for c in state['player_hand']],
        'deck_count': len(state['deck']),
        'turn_count': state['turn_count'],
        'uno_alert': (
            'BOT' if len(state['bot_hand']) == 1
            else ('JOGADOR' if len(state['player_hand']) == 1 else None)
        ),
    }


def apply_bot_card_play(state, chosen_card, events, drew_before_play=False):
    """
    Executa o descarte de uma carta pelo Bot e aplica seus efeitos.
    Retorna True se o Bot deve jogar novamente (carta de ação/bloqueio em 1v1),
    ou False se a vez passa ao jogador.
    """
    state['bot_hand'] = [c for c in state['bot_hand'] if c['id'] != chosen_card['id']]
    state['discard_pile'].append(chosen_card)
    state['turn_count'] += 1

    # Define a cor ativa da mesa
    if chosen_card['type'] == 'wild':
        chosen_color = choose_best_bot_color(state['bot_hand'])
        state['current_color'] = chosen_color
        chosen_color_name = COLOR_NAMES[chosen_color]
    else:
        state['current_color'] = chosen_card['color']
        chosen_color_name = COLOR_NAMES[chosen_card['color']]

    prefix = 'Após comprar, o Bot jogou' if drew_before_play else 'Bot jogou'
    uno_suffix = ' 🔔 O Bot gritou UNO (1 carta restante)!' if len(state['bot_hand']) == 1 else ''

    # Verifica se o Bot venceu a partida
    if len(state['bot_hand']) == 0:
        state['status'] = 'finished'
        state['winner'] = 'BOT'
        state['turn'] = 'none'
        msg = f"🤖 Fim de jogo! {prefix} {chosen_card['display_name']} e ficou sem cartas. O Bot venceu!"
        state['message'] = msg
        append_log(state, msg)
        events.append(make_step_snapshot(state, 'bot', 'win', msg, chosen_card))
        return False

    # Cartas Coringa do Bot
    if chosen_card['value'] == 'wild_draw4':
        drawn_for_player = draw_cards_from_deck(state, 4)
        state['player_hand'].extend(drawn_for_player)
        nomes_compradas = ', '.join(c['display_name'] for c in drawn_for_player)
        msg = (
            f"🤖 {prefix} Coringa +4 e escolheu a cor {chosen_color_name}! "
            f"Você comprou +4 cartas ({nomes_compradas}) e perdeu a vez.{uno_suffix}"
        )
        state['message'] = msg
        append_log(state, msg)
        events.append(make_step_snapshot(state, 'bot', 'play_wild_draw4', msg, chosen_card))
        return True  # Bot joga novamente

    if chosen_card['value'] == 'wild':
        msg = (
            f"🤖 {prefix} Coringa e escolheu a cor {chosen_color_name}!{uno_suffix} Sua vez!"
        )
        state['message'] = msg
        append_log(state, msg)
        events.append(make_step_snapshot(state, 'bot', 'play_wild', msg, chosen_card))
        return False  # Passa a vez para o jogador

    # Cartas de ação coloridas no modo 1v1
    if chosen_card['value'] == 'skip':
        msg = f"🤖 {prefix} {chosen_card['display_name']}! Sua vez foi pulada.{uno_suffix}"
        state['message'] = msg
        append_log(state, msg)
        events.append(make_step_snapshot(state, 'bot', 'play_action', msg, chosen_card))
        return True  # Bot joga novamente

    if chosen_card['value'] == 'reverse':
        msg = f"🤖 {prefix} {chosen_card['display_name']}! No 1x1 a vez volta para o Bot.{uno_suffix}"
        state['message'] = msg
        append_log(state, msg)
        events.append(make_step_snapshot(state, 'bot', 'play_action', msg, chosen_card))
        return True  # Bot joga novamente

    if chosen_card['value'] == 'draw2':
        drawn_for_player = draw_cards_from_deck(state, 2)
        state['player_hand'].extend(drawn_for_player)
        nomes_compradas = ', '.join(c['display_name'] for c in drawn_for_player)
        msg = (
            f"🤖 {prefix} {chosen_card['display_name']}! "
            f"Você comprou +2 cartas ({nomes_compradas}) e perdeu a vez.{uno_suffix}"
        )
        state['message'] = msg
        append_log(state, msg)
        events.append(make_step_snapshot(state, 'bot', 'play_draw2', msg, chosen_card))
        return True  # Bot joga novamente

    # Carta numérica normal: passa a vez para o jogador
    msg = f"🤖 {prefix} {chosen_card['display_name']}.{uno_suffix} Sua vez!"
    state['message'] = msg
    append_log(state, msg)
    events.append(make_step_snapshot(state, 'bot', 'play', msg, chosen_card))
    return False


def execute_bot_turns(state, events):
    """
    Executa o(s) turno(s) do Bot de forma inteligente e automática.
    Caso o Bot jogue Pular, Inverter, +2 ou Coringa +4, ele continua jogando até passar a vez ou vencer.
    """
    safety_counter = 0
    while state['status'] == 'playing' and state['turn'] == 'bot' and safety_counter < 30:
        safety_counter += 1
        top_card = state['discard_pile'][-1]
        active_color = get_active_color(state)
        playable = [c for c in state['bot_hand'] if is_card_playable(c, top_card, active_color)]

        if playable:
            chosen = choose_best_bot_card(playable, state['bot_hand'], len(state['player_hand']))
            keep_turn = apply_bot_card_play(state, chosen, events, drew_before_play=False)
            if not keep_turn and state['status'] == 'playing':
                state['turn'] = 'player'
                state['has_drawn_this_turn'] = False
                break
        else:
            # Bot não tem carta válida: compra 1 carta do monte
            drawn = draw_cards_from_deck(state, 1)[0]
            state['bot_hand'].append(drawn)

            if is_card_playable(drawn, top_card, active_color):
                draw_msg = '🤖 Bot não tinha carta compatível e comprou 1 carta do monte...'
                append_log(state, draw_msg)
                events.append(make_step_snapshot(state, 'bot', 'draw', draw_msg))

                keep_turn = apply_bot_card_play(state, drawn, events, drew_before_play=True)
                if not keep_turn and state['status'] == 'playing':
                    state['turn'] = 'player'
                    state['has_drawn_this_turn'] = False
                    break
            else:
                state['turn_count'] += 1
                state['turn'] = 'player'
                state['has_drawn_this_turn'] = False
                msg = '🤖 Bot não tinha jogada válida, comprou 1 carta e passou a vez. Sua vez!'
                state['message'] = msg
                append_log(state, msg)
                events.append(make_step_snapshot(state, 'bot', 'draw_pass', msg))
                break


def play_player_card(state, card_id, chosen_color=None):
    """
    Processa a jogada de uma carta escolhida pelo jogador humano.
    Para cartas Coringa e Coringa +4, recebe `chosen_color` ('red', 'blue', 'green' ou 'yellow').
    """
    events = []
    if state['status'] != 'playing':
        return False, 'A partida já foi encerrada. Inicie um novo jogo!', events

    if state['turn'] != 'player':
        return False, 'Aguarde! Não é a sua vez de jogar.', events

    card = next((c for c in state['player_hand'] if c['id'] == card_id), None)
    if not card:
        return False, 'Carta não encontrada na sua mão.', events

    top_card = state['discard_pile'][-1]
    active_color = get_active_color(state)
    if not is_card_playable(card, top_card, active_color):
        cor_nome = COLOR_NAMES[active_color]
        return (
            False,
            f"Jogada inválida! {card['display_name']} não combina com a cor ativa ({cor_nome}) nem com {top_card['display_name']}.",
            events,
        )

    # Validação da cor escolhida ao jogar Coringa ou Coringa +4
    if card['type'] == 'wild':
        if chosen_color not in VALID_COLORS:
            if len(state['player_hand']) == 1:
                chosen_color = active_color
            else:
                return False, 'Escolha uma cor válida (Vermelho, Azul, Verde ou Amarelo) para jogar o Coringa!', events

    # Remove da mão do jogador e coloca no topo do descarte
    state['player_hand'] = [c for c in state['player_hand'] if c['id'] != card_id]
    state['discard_pile'].append(card)
    state['turn_count'] += 1
    state['has_drawn_this_turn'] = False

    if card['type'] == 'wild':
        state['current_color'] = chosen_color
    else:
        state['current_color'] = card['color']

    chosen_color_name = COLOR_NAMES[state['current_color']]
    uno_suffix = ' 🔥 UNO! Você está com apenas 1 carta!' if len(state['player_hand']) == 1 else ''

    # Condição de vitória do jogador
    if len(state['player_hand']) == 0:
        state['status'] = 'finished'
        state['winner'] = 'JOGADOR'
        state['turn'] = 'none'
        msg = f"🏆 Vitória! Você jogou {card['display_name']}, esvaziou sua mão e venceu a partida!"
        state['message'] = msg
        append_log(state, msg)
        events.append(make_step_snapshot(state, 'player', 'win', msg, card))
        return True, msg, events

    # Efeito do Coringa +4: Bot compra 4 cartas, perde a vez e nova cor entra em vigor
    if card['value'] == 'wild_draw4':
        drawn_for_bot = draw_cards_from_deck(state, 4)
        state['bot_hand'].extend(drawn_for_bot)
        state['turn'] = 'player'
        msg = (
            f"🌈💥 Você jogou Coringa +4 e escolheu {chosen_color_name}! "
            f"O Bot comprou +4 cartas e perdeu a vez — jogue novamente!{uno_suffix}"
        )
        state['message'] = msg
        append_log(state, msg)
        events.append(make_step_snapshot(state, 'player', 'play_wild_draw4', msg, card))
        return True, msg, events

    # Efeito do Coringa simples: altera a cor ativa e passa a vez para o Bot
    if card['value'] == 'wild':
        player_msg = f"🌈 Você jogou Coringa e escolheu a cor {chosen_color_name}!{uno_suffix}"
        append_log(state, player_msg)
        events.append(make_step_snapshot(state, 'player', 'play_wild', player_msg, card))

        state['turn'] = 'bot'
        execute_bot_turns(state, events)
        return True, state['message'], events

    # Efeitos das cartas de ação coloridas (em 1v1, Pular, Inverter e +2 mantêm a vez com o jogador)
    if card['value'] == 'skip':
        state['turn'] = 'player'
        msg = f"⚡ Você jogou {card['display_name']}! A vez do Bot foi pulada — jogue novamente!{uno_suffix}"
        state['message'] = msg
        append_log(state, msg)
        events.append(make_step_snapshot(state, 'player', 'play_action', msg, card))
        return True, msg, events

    if card['value'] == 'reverse':
        state['turn'] = 'player'
        msg = f"🔄 Você jogou {card['display_name']}! No duelo 1x1 a ordem volta para você — jogue novamente!{uno_suffix}"
        state['message'] = msg
        append_log(state, msg)
        events.append(make_step_snapshot(state, 'player', 'play_action', msg, card))
        return True, msg, events

    if card['value'] == 'draw2':
        drawn_for_bot = draw_cards_from_deck(state, 2)
        state['bot_hand'].extend(drawn_for_bot)
        state['turn'] = 'player'
        msg = f"💥 Você jogou {card['display_name']}! O Bot comprou +2 cartas e perdeu a vez — jogue novamente!{uno_suffix}"
        state['message'] = msg
        append_log(state, msg)
        events.append(make_step_snapshot(state, 'player', 'play_draw2', msg, card))
        return True, msg, events

    # Carta numérica: passa a vez para o Bot
    player_msg = f"Você jogou {card['display_name']}.{uno_suffix}"
    append_log(state, player_msg)
    events.append(make_step_snapshot(state, 'player', 'play', player_msg, card))

    state['turn'] = 'bot'
    execute_bot_turns(state, events)
    return True, state['message'], events


def draw_player_card(state):
    """
    Jogador clica no monte para comprar 1 carta.
    - Se a carta comprada for jogável (incluindo Coringa / +4), o jogador pode jogá-la imediatamente
      ou clicar em 'Passar Vez'.
    - Se a carta comprada não combinar com o topo/cor ativa, a vez passa automaticamente para o Bot.
    """
    events = []
    if state['status'] != 'playing':
        return False, 'A partida já foi encerrada. Inicie um novo jogo!', events

    if state['turn'] != 'player':
        return False, 'Aguarde! Não é a sua vez de jogar.', events

    if state.get('has_drawn_this_turn'):
        return (
            False,
            'Você já comprou 1 carta neste turno! Jogue uma carta válida ou clique em "Passar Vez".',
            events,
        )

    drawn_card = draw_cards_from_deck(state, 1)[0]
    state['player_hand'].append(drawn_card)
    top_card = state['discard_pile'][-1]
    active_color = get_active_color(state)

    if is_card_playable(drawn_card, top_card, active_color):
        state['has_drawn_this_turn'] = True
        msg = (
            f"🃏 Você comprou {drawn_card['display_name']}! "
            f"Ela pode ser jogada agora — clique nela ou em 'Passar Vez'."
        )
        state['message'] = msg
        append_log(state, f"Você comprou {drawn_card['display_name']} (jogável).")
        events.append(make_step_snapshot(state, 'player', 'draw_playable', msg, drawn_card))
        return True, msg, events

    # Carta comprada não é jogável -> passa a vez para o Bot automaticamente
    state['has_drawn_this_turn'] = False
    state['turn_count'] += 1
    alvo_desc = (
        f"cor ativa {COLOR_NAMES[active_color]}"
        if top_card.get('type') == 'wild'
        else top_card['display_name']
    )
    draw_msg = f"🃏 Você comprou {drawn_card['display_name']} (não combina com {alvo_desc}). Vez do Bot!"
    append_log(state, draw_msg)
    events.append(make_step_snapshot(state, 'player', 'draw_pass', draw_msg, drawn_card))

    state['turn'] = 'bot'
    execute_bot_turns(state, events)
    return True, state['message'], events


def pass_player_turn(state):
    """
    Permite ao jogador passar a vez após ter comprado 1 carta jogável e optar por mantê-la.
    """
    events = []
    if state['status'] != 'playing' or state['turn'] != 'player':
        return False, 'Não é possível passar a vez agora.', events

    if not state.get('has_drawn_this_turn'):
        return False, 'Você precisa comprar 1 carta do monte antes de passar a vez!', events

    state['has_drawn_this_turn'] = False
    state['turn_count'] += 1
    pass_msg = '⏭️ Você optou por passar a vez após comprar. Vez do Bot!'
    append_log(state, pass_msg)
    events.append(make_step_snapshot(state, 'player', 'pass', pass_msg))

    state['turn'] = 'bot'
    execute_bot_turns(state, events)
    return True, state['message'], events


def serialize_state_for_client(state, stats=None, events=None, ok=True):
    """
    Prepara o payload JSON seguro para o frontend (sem revelar as cartas da mão do Bot).
    Marca também quais cartas na mão do jogador são válidas para jogar no momento.
    """
    top_card = state['discard_pile'][-1]
    current_color = get_active_color(state)
    is_player_turn = state['status'] == 'playing' and state['turn'] == 'player'

    player_hand_annotated = []
    for card in state['player_hand']:
        c_copy = dict(card)
        c_copy['playable'] = bool(is_player_turn and is_card_playable(card, top_card, current_color))
        player_hand_annotated.append(c_copy)

    has_playable_card = any(c['playable'] for c in player_hand_annotated)

    return {
        'ok': ok,
        'status': state['status'],
        'winner': state['winner'],
        'turn': state['turn'],
        'turn_count': state['turn_count'],
        'has_drawn_this_turn': state.get('has_drawn_this_turn', False),
        'has_playable_card': has_playable_card,
        'message': state['message'],
        'top_card': top_card,
        'current_color': current_color,
        'current_color_name': COLOR_NAMES[current_color],
        'deck_count': len(state['deck']),
        'discard_count': len(state['discard_pile']),
        'bot_card_count': len(state['bot_hand']),
        'player_hand': player_hand_annotated,
        'log': state.get('log', []),
        'events': events or [],
        'stats': stats or {},
    }
