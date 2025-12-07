# -*- coding: utf-8 -*-
''' Doudizhu-Easy Game '''
import functools
from heapq import merge
import numpy as np

from rlcard.games.doudizhu_easy.utils import cards2str, doudizhu_easy_sort_card, CARD_RANK_STR
from rlcard.games.doudizhu_easy import Player
from rlcard.games.doudizhu_easy import Round
from rlcard.games.doudizhu_easy import Judger

class DoudizhuEasyGame:
    def __init__(self, allow_step_back=False):
        self.allow_step_back = allow_step_back
        self.np_random = np.random.RandomState()
        self.num_players = 3

    def init_game(self):
        self.winner_id = None
        self.history = []
        self.players = [Player(num, self.np_random) for num in range(self.num_players)]
        self.played_cards = [np.zeros((len(CARD_RANK_STR), ), dtype=np.int32) for _ in range(self.num_players)]
        self.round = Round(self.np_random, self.played_cards)
        self.round.initiate(self.players)
        self.judger = Judger(self.players, self.np_random)
        player_id = self.round.current_player
        self.state = self.get_state(player_id)
        return self.state, player_id

    def step(self, action):
        player = self.players[self.round.current_player]
        self.round.proceed_round(player, action)
        if action != 'pass':
            self.judger.calc_playable_cards(player)
        if self.judger.judge_game(self.players, self.round.current_player):
            self.winner_id = self.round.current_player
        next_id = (player.player_id + 1) % len(self.players)
        self.round.current_player = next_id
        state = self.get_state(next_id)
        self.state = state
        return state, next_id

    def step_back(self):
        if not self.round.trace:
            return False
        self.winner_id = None
        player_id, cards = self.round.step_back(self.players)
        if cards != 'pass':
            self.players[player_id].played_cards = self.round.find_last_played_cards_in_trace(player_id)
        self.players[player_id].play_back()
        if cards != 'pass':
            self.judger.restore_playable_cards(player_id)
        self.state = self.get_state(self.round.current_player)
        return True

    def get_state(self, player_id):
        player = self.players[player_id]
        others_hands = self._get_others_current_hand(player)
        num_cards_left = [len(self.players[i].current_hand) for i in range(self.num_players)]
        if self.is_over():
            actions = []
        else:
            actions = list(player.available_actions(self.round.greater_player, self.judger))
        state = player.get_state(self.round.public, others_hands, num_cards_left, actions)
        return state

    @staticmethod
    def get_num_actions():
        return 19

    def get_player_id(self):
        return self.round.current_player

    def get_num_players(self):
        return self.num_players

    def is_over(self):
        return self.winner_id is not None

    def _get_others_current_hand(self, player):
        up = self.players[(player.player_id+1) % len(self.players)]
        down = self.players[(player.player_id-1) % len(self.players)]
        others_hand = merge(up.current_hand, down.current_hand, key=functools.cmp_to_key(doudizhu_easy_sort_card))
        return cards2str(others_hand)
