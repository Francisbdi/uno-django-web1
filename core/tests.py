import json
from django.test import Client, TestCase
from django.urls import reverse

from .models import Partida
from .uno_engine import (
    VALID_COLORS,
    choose_best_bot_color,
    create_deck,
    execute_bot_turns,
    init_game_state,
    is_card_playable,
    play_player_card,
)
from .views import SESSION_KEY


class UnoEngineAndApiTests(TestCase):
    def setUp(self):
        self.client = Client()

    def test_deck_composition(self):
        """O baralho oficial deve conter 108 cartas (100 coloridas + 4 Coringa + 4 Coringa +4)."""
        deck = create_deck()
        self.assertEqual(len(deck), 108)
        wilds = [c for c in deck if c['value'] == 'wild']
        wild_draw4s = [c for c in deck if c['value'] == 'wild_draw4']
        self.assertEqual(len(wilds), 4)
        self.assertEqual(len(wild_draw4s), 4)

        colors = {c['color'] for c in deck}
        self.assertEqual(colors, {'red', 'blue', 'green', 'yellow', 'wild'})
        values = {c['value'] for c in deck}
        self.assertTrue({'0', '9', 'skip', 'reverse', 'draw2', 'wild', 'wild_draw4'}.issubset(values))

    def test_initial_game_state(self):
        """A partida deve iniciar com 7 cartas para cada jogador e 1 carta numérica colorida na mesa."""
        for _ in range(15):
            state = init_game_state()
            self.assertEqual(len(state['player_hand']), 7)
            self.assertEqual(len(state['bot_hand']), 7)
            self.assertEqual(len(state['discard_pile']), 1)
            self.assertEqual(len(state['deck']), 93)
            top = state['discard_pile'][-1]
            self.assertEqual(top['type'], 'number')
            self.assertIn(top['color'], VALID_COLORS)
            self.assertEqual(state['current_color'], top['color'])

    def test_card_matching_rules(self):
        """Cartas coloridas combinam em cor ativa ou valor; Coringa e +4 servem sobre qualquer carta."""
        top = {'color': 'red', 'value': '5', 'type': 'number'}
        self.assertTrue(is_card_playable({'color': 'red', 'value': '9', 'type': 'number'}, top, 'red'))
        self.assertTrue(is_card_playable({'color': 'blue', 'value': '5', 'type': 'number'}, top, 'red'))
        self.assertFalse(is_card_playable({'color': 'green', 'value': '2', 'type': 'number'}, top, 'red'))
        self.assertTrue(is_card_playable({'color': 'wild', 'value': 'wild', 'type': 'wild'}, top, 'red'))
        self.assertTrue(is_card_playable({'color': 'wild', 'value': 'wild_draw4', 'type': 'wild'}, top, 'red'))

        # Quando há um Coringa na mesa com cor ativa 'yellow', só cartas amarelas ou outros Coringas servem
        wild_top = {'color': 'wild', 'value': 'wild', 'type': 'wild'}
        self.assertTrue(is_card_playable({'color': 'yellow', 'value': '3', 'type': 'number'}, wild_top, 'yellow'))
        self.assertFalse(is_card_playable({'color': 'red', 'value': '3', 'type': 'number'}, wild_top, 'yellow'))
        self.assertTrue(is_card_playable({'color': 'wild', 'value': 'wild_draw4', 'type': 'wild'}, wild_top, 'yellow'))

    def test_draw2_card_effect_in_1v1(self):
        """Jogar +2 deve fazer o Bot comprar 2 cartas e manter a vez com o jogador."""
        state = init_game_state()
        state['discard_pile'] = [{
            'id': 'red_5_1', 'color': 'red', 'color_name': 'Vermelho',
            'value': '5', 'label': '5', 'action_title': 'Número 5',
            'display_name': '5 Vermelho', 'type': 'number',
        }]
        state['current_color'] = 'red'
        state['player_hand'] = [
            {
                'id': 'red_draw2_99', 'color': 'red', 'color_name': 'Vermelho',
                'value': 'draw2', 'label': '+2', 'action_title': 'Comprar +2',
                'display_name': 'Comprar +2 Vermelho', 'type': 'action',
            },
            {
                'id': 'blue_1_98', 'color': 'blue', 'color_name': 'Azul',
                'value': '1', 'label': '1', 'action_title': 'Número 1',
                'display_name': '1 Azul', 'type': 'number',
            },
        ]
        initial_bot_cards = len(state['bot_hand'])
        ok, _, _ = play_player_card(state, 'red_draw2_99')
        self.assertTrue(ok)
        self.assertEqual(len(state['bot_hand']), initial_bot_cards + 2)
        self.assertEqual(state['turn'], 'player')

    def test_wild_draw4_card_effect_in_1v1(self):
        """Jogar Coringa +4 deve mudar a cor ativa, fazer o Bot comprar 4 cartas e manter a vez com o jogador."""
        state = init_game_state()
        state['discard_pile'] = [{
            'id': 'green_7_1', 'color': 'green', 'color_name': 'Verde',
            'value': '7', 'label': '7', 'action_title': 'Número 7',
            'display_name': '7 Verde', 'type': 'number',
        }]
        state['current_color'] = 'green'
        state['player_hand'] = [
            {
                'id': 'wild_draw4_105', 'color': 'wild', 'color_name': 'Coringa',
                'value': 'wild_draw4', 'label': '+4', 'action_title': 'Coringa +4',
                'display_name': 'Coringa +4', 'type': 'wild',
            },
            {
                'id': 'yellow_2_98', 'color': 'yellow', 'color_name': 'Amarelo',
                'value': '2', 'label': '2', 'action_title': 'Número 2',
                'display_name': '2 Amarelo', 'type': 'number',
            },
        ]
        initial_bot_cards = len(state['bot_hand'])

        # Sem escolher cor deve falhar
        ok_fail, _, _ = play_player_card(state, 'wild_draw4_105')
        self.assertFalse(ok_fail)

        # Escolhendo cor 'yellow' deve aplicar +4 e manter a vez com o jogador
        ok, _, _ = play_player_card(state, 'wild_draw4_105', chosen_color='yellow')
        self.assertTrue(ok)
        self.assertEqual(state['current_color'], 'yellow')
        self.assertEqual(len(state['bot_hand']), initial_bot_cards + 4)
        self.assertEqual(state['turn'], 'player')

    def test_bot_plays_wild_and_chooses_most_frequent_color(self):
        """Bot deve jogar Coringa quando não tem cor compatível e escolher a cor predominante na mão."""
        state = init_game_state()
        state['turn'] = 'bot'
        state['discard_pile'] = [{
            'id': 'red_8_1', 'color': 'red', 'color_name': 'Vermelho',
            'value': '8', 'label': '8', 'action_title': 'Número 8',
            'display_name': '8 Vermelho', 'type': 'number',
        }]
        state['current_color'] = 'red'
        state['bot_hand'] = [
            {
                'id': 'wild_101', 'color': 'wild', 'color_name': 'Coringa',
                'value': 'wild', 'label': '✦', 'action_title': 'Coringa',
                'display_name': 'Coringa', 'type': 'wild',
            },
            {
                'id': 'blue_2_1', 'color': 'blue', 'color_name': 'Azul',
                'value': '2', 'label': '2', 'action_title': 'Número 2',
                'display_name': '2 Azul', 'type': 'number',
            },
            {
                'id': 'blue_6_2', 'color': 'blue', 'color_name': 'Azul',
                'value': '6', 'label': '6', 'action_title': 'Número 6',
                'display_name': '6 Azul', 'type': 'number',
            },
            {
                'id': 'green_1_3', 'color': 'green', 'color_name': 'Verde',
                'value': '1', 'label': '1', 'action_title': 'Número 1',
                'display_name': '1 Verde', 'type': 'number',
            },
        ]

        events = []
        execute_bot_turns(state, events)
        self.assertEqual(state['discard_pile'][-1]['value'], 'wild')
        self.assertEqual(state['current_color'], 'blue')
        self.assertEqual(state['turn'], 'player')
        self.assertIn('Azul', state['message'])

    def test_bot_color_choice_when_only_wilds_in_hand(self):
        """Quando o Bot só possui cartas Coringa na mão, deve escolher uma cor válida aleatoriamente."""
        only_wilds = [{'color': 'wild', 'value': 'wild', 'type': 'wild'}]
        chosen = choose_best_bot_color(only_wilds)
        self.assertIn(chosen, VALID_COLORS)

    def test_api_play_wild_card_requires_and_applies_color(self):
        """O endpoint /api/play-card/ deve aceitar chosen_color para Coringa e atualizar current_color."""
        self.client.get(reverse('api_state'))
        session = self.client.session
        state = session[SESSION_KEY]
        state['discard_pile'] = [{
            'id': 'red_3_1', 'color': 'red', 'color_name': 'Vermelho',
            'value': '3', 'label': '3', 'action_title': 'Número 3',
            'display_name': '3 Vermelho', 'type': 'number',
        }]
        state['current_color'] = 'red'
        state['player_hand'] = [
            {
                'id': 'wild_draw4_200', 'color': 'wild', 'color_name': 'Coringa',
                'value': 'wild_draw4', 'label': '+4', 'action_title': 'Coringa +4',
                'display_name': 'Coringa +4', 'type': 'wild',
            },
            {
                'id': 'blue_9_201', 'color': 'blue', 'color_name': 'Azul',
                'value': '9', 'label': '9', 'action_title': 'Número 9',
                'display_name': '9 Azul', 'type': 'number',
            },
        ]
        session[SESSION_KEY] = state
        session.save()

        # Sem chosen_color retorna 400
        bad_resp = self.client.post(
            reverse('api_play_card'),
            data=json.dumps({'card_id': 'wild_draw4_200'}),
            content_type='application/json',
        )
        self.assertEqual(bad_resp.status_code, 400)

        # Com chosen_color='blue' retorna 200 e ativa cor azul
        ok_resp = self.client.post(
            reverse('api_play_card'),
            data=json.dumps({'card_id': 'wild_draw4_200', 'chosen_color': 'blue'}),
            content_type='application/json',
        )
        self.assertEqual(ok_resp.status_code, 200)
        payload = ok_resp.json()
        self.assertTrue(payload['ok'])
        self.assertEqual(payload['current_color'], 'blue')
        self.assertEqual(payload['current_color_name'], 'Azul')

    def test_player_victory_persists_in_sqlite(self):
        """Quando o jogador joga sua última carta, vence a partida e salva no banco SQLite."""
        self.client.get(reverse('api_state'))
        session = self.client.session
        state = session[SESSION_KEY]
        state['discard_pile'] = [{
            'id': 'green_4_1', 'color': 'green', 'color_name': 'Verde',
            'value': '4', 'label': '4', 'action_title': 'Número 4',
            'display_name': '4 Verde', 'type': 'number',
        }]
        state['current_color'] = 'green'
        state['player_hand'] = [{
            'id': 'green_9_99', 'color': 'green', 'color_name': 'Verde',
            'value': '9', 'label': '9', 'action_title': 'Número 9',
            'display_name': '9 Verde', 'type': 'number',
        }]
        session[SESSION_KEY] = state
        session.save()

        response = self.client.post(
            reverse('api_play_card'),
            data=json.dumps({'card_id': 'green_9_99'}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload['status'], 'finished')
        self.assertEqual(payload['winner'], 'JOGADOR')
        self.assertEqual(Partida.objects.count(), 1)
        partida = Partida.objects.first()
        self.assertEqual(partida.vencedor, Partida.VencedorChoices.JOGADOR)
