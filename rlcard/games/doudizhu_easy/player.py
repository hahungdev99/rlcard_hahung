# -*- coding: utf-8 -*-
''' Doudizhu-Easy Player '''
import functools

from rlcard.games.doudizhu_easy.utils import get_gt_cards
from rlcard.games.doudizhu_easy.utils import cards2str, doudizhu_easy_sort_str

class DoudizhuEasyPlayer:
    def __init__(self, player_id, np_random):
        self.np_random = np_random
        self.player_id = player_id
        self.initial_hand = None
        self._current_hand = []
        self.role = ''
        self.played_cards = None
        # Record removed cards to support step_back
        self._recorded_played_cards = []

    @property
    def current_hand(self):
        return self._current_hand

    def set_current_hand(self, value):
        self._current_hand = value

    def get_state(self, public, others_hands, num_cards_left, actions):
        state = {}
        state['seen_cards'] = public['seen_cards']
        state['landlord'] = public['landlord']
        state['trace'] = public['trace'].copy()
        state['played_cards'] = public['played_cards']
        state['self'] = self.player_id
        state['current_hand'] = cards2str(self._current_hand)
        state['others_hand'] = others_hands
        state['num_cards_left'] = num_cards_left
        state['actions'] = actions
        return state

    def available_actions(self, greater_player=None, judger=None):
        if greater_player is None or greater_player.player_id == self.player_id:
            return judger.get_playable_cards(self)
        else:
            return get_gt_cards(self, greater_player)

    def play(self, action, greater_player=None):
        trans = {'B': 'BJ', 'R': 'RJ'}
        if action == 'pass':
            self._recorded_played_cards.append([])
            return greater_player
        removed_cards = []
        self.played_cards = action
        for play_card in action:
            if play_card in trans:
                play_card_rank = ''
                play_card_suit = 'BJ' if play_card == 'B' else 'RJ'
            else:
                play_card_rank = play_card
                play_card_suit = None
            for idx, remain_card in enumerate(self._current_hand):
                match = False
                if remain_card.rank == '':
                    # joker
                    if play_card_rank == '' and ((play_card == 'B' and remain_card.suit == 'BJ') or (play_card == 'R' and remain_card.suit == 'RJ')):
                        match = True
                else:
                    if play_card_rank == remain_card.rank:
                        match = True
                if match:
                    removed_cards.append(self._current_hand[idx])
                    self._current_hand.remove(self._current_hand[idx])
                    break
        self._recorded_played_cards.append(removed_cards)
        return self

    def play_back(self):
        removed_cards = self._recorded_played_cards.pop()
        self._current_hand.extend(removed_cards)
        self._current_hand.sort(key=functools.cmp_to_key(doudizhu_easy_sort_str))
