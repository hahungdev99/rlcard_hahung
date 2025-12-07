# -*- coding: utf-8 -*-
''' Doudizhu-Easy Judger '''
import numpy as np
import collections

from rlcard.games.doudizhu_easy.utils import CARD_RANK_STR, CARD_RANK_STR_INDEX
from rlcard.games.doudizhu_easy.utils import cards2str, contains_cards

class DoudizhuEasyJudger:
    def __init__(self, players, np_random):
        self.playable_cards = [set() for _ in range(3)]
        self._recorded_removed_playable_cards = [[] for _ in range(3)]
        for player in players:
            player_id = player.player_id
            current_hand = cards2str(player.current_hand)
            self.playable_cards[player_id] = self.playable_cards_from_hand(current_hand)

    @staticmethod
    def playable_cards_from_hand(current_hand):
        cards_dict = collections.defaultdict(int)
        for c in current_hand:
            cards_dict[c] += 1
        # joker counts: treat B,R individually (rank '') in original, but we have chars
        playable = set()
        # solo
        for r in CARD_RANK_STR:
            if cards_dict[r] >= 1:
                playable.add(r)
        # pair (only for 2,3,4,5)
        for r in ['2','3','4','5']:
            if cards_dict[r] >= 2:
                playable.add(r*2)
        # trio
        for r in ['2','3','4','5']:
            if cards_dict[r] >= 3:
                playable.add(r*3)
        # bomb
        for r in ['2','3','4','5']:
            if cards_dict[r] >= 4:
                playable.add(r*4)
        # rocket BR
        if cards_dict['B'] >= 1 and cards_dict['R'] >= 1:
            playable.add('BR')
        return playable

    def calc_playable_cards(self, player):
        removed_playable = []
        player_id = player.player_id
        current_hand = cards2str(player.current_hand)
        old = self.playable_cards[player_id].copy()
        for action in old:
            if not contains_cards(current_hand, action):
                removed_playable.append(action)
                self.playable_cards[player_id].remove(action)
        # recompute newly available ones (simple recompute to be safe)
        recomputed = self.playable_cards_from_hand(current_hand)
        for action in recomputed:
            if action not in self.playable_cards[player_id]:
                self.playable_cards[player_id].add(action)
        self._recorded_removed_playable_cards[player_id].append(removed_playable)
        return self.playable_cards[player_id]

    def restore_playable_cards(self, player_id):
        removed = self._recorded_removed_playable_cards[player_id].pop()
        self.playable_cards[player_id].update(removed)

    def get_playable_cards(self, player):
        return self.playable_cards[player.player_id]

    @staticmethod
    def judge_game(players, player_id):
        return len(players[player_id].current_hand) == 0

    @staticmethod
    def judge_payoffs(landlord_id, winner_id):
        payoffs = np.array([0,0,0])
        if winner_id == landlord_id:
            payoffs[landlord_id] = 1
        else:
            for i in range(3):
                if i != landlord_id:
                    payoffs[i] = 1
        return payoffs
