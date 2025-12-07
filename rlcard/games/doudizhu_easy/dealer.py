# -*- coding: utf-8 -*-
''' Doudizhu-Easy Dealer '''
import functools

from rlcard.utils import init_54_deck
from rlcard.games.doudizhu_easy.utils import cards2str, doudizhu_easy_sort_card

class DoudizhuEasyDealer:
    def __init__(self, np_random):
        self.np_random = np_random
        # Build 18-card deck: ranks 2,3,4,5 each 4 copies; B,R each 1
        full_deck = init_54_deck()
        # Filter ranks to keep only 2,3,4,5 plus jokers B,R
        easy_deck = []
        kept_ranks = set(['2','3','4','5'])
        kept_suits = set(['BJ','RJ'])  # jokers represented by suit only
        for card in full_deck:
            if card.rank in kept_ranks:
                easy_deck.append(card)
            elif card.rank == '' and card.suit in ['BJ','RJ']:
                easy_deck.append(card)
        # Now we have all 2..5 (each 4) + both jokers once each => 18
        self.deck = easy_deck
        self.deck.sort(key=functools.cmp_to_key(doudizhu_easy_sort_card))
        self.landlord = None

    def shuffle(self):
        self.np_random.shuffle(self.deck)

    def deal_cards(self, players):
        # Deal 5 cards to each player
        hand_num = 5
        for index, player in enumerate(players):
            current_hand = self.deck[index*hand_num:(index+1)*hand_num]
            current_hand.sort(key=functools.cmp_to_key(doudizhu_easy_sort_card))
            player.set_current_hand(current_hand)
            player.initial_hand = cards2str(player.current_hand)

    def determine_role(self, players):
        self.shuffle()
        self.deal_cards(players)
        # Default landlord = player 0 for simplicity
        players[0].role = 'landlord'
        self.landlord = players[0]
        players[1].role = 'peasant'
        players[2].role = 'peasant'
        # Give landlord the 3 bottom cards
        self.landlord.current_hand.extend(self.deck[-3:])
        self.landlord.current_hand.sort(key=functools.cmp_to_key(doudizhu_easy_sort_card))
        self.landlord.initial_hand = cards2str(self.landlord.current_hand)
        return self.landlord.player_id
