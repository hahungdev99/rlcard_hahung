''' Doudizhu-Easy utils '''
import os
import json
from collections import OrderedDict
import threading
import collections

import rlcard

ROOT_PATH = rlcard.__path__[0]

# Load JSON lookup tables for easy environment
action_space_path = os.path.join(ROOT_PATH, 'games/doudizhu_easy/jsondata/action_space.txt')
with open(action_space_path, 'r') as f:
    ID_2_ACTION = f.readline().strip().split()
    ACTION_2_ID = {}
    for i, action in enumerate(ID_2_ACTION):
        ACTION_2_ID[action] = i

card_type_path = os.path.join(ROOT_PATH, 'games/doudizhu_easy/jsondata/card_type.json')
with open(card_type_path, 'r') as f:
    data = json.load(f, object_pairs_hook=OrderedDict)
    CARD_TYPE = (data, list(data), set(data))

type_card_path = os.path.join(ROOT_PATH, 'games/doudizhu_easy/jsondata/type_card.json')
with open(type_card_path, 'r') as f:
    TYPE_CARD = json.load(f, object_pairs_hook=OrderedDict)

# Rank lists for easy env
CARD_RANK_STR = ['2', '3', '4', '5', 'B', 'R']
CARD_RANK_STR_INDEX = {r: i for i, r in enumerate(CARD_RANK_STR)}

INDEX = OrderedDict((r, i) for i, r in enumerate(CARD_RANK_STR))


def doudizhu_easy_sort_str(card_1, card_2):
    key_1 = CARD_RANK_STR.index(card_1)
    key_2 = CARD_RANK_STR.index(card_2)
    if key_1 > key_2:
        return 1
    if key_1 < key_2:
        return -1
    return 0


def doudizhu_easy_sort_card(card_1, card_2):
    ''' Compare two Card objects by easy rank order '''
    def key(card):
        if card.rank == '':
            # joker: suit is 'BJ' or 'RJ'; map to 'B'/'R'
            r = 'B' if card.suit == 'BJ' else 'R'
        else:
            r = card.rank
        return CARD_RANK_STR.index(r)
    k1 = key(card_1)
    k2 = key(card_2)
    if k1 > k2:
        return 1
    if k1 < k2:
        return -1
    return 0


def cards2str_with_suit(cards):
    return ' '.join([card.suit+card.rank for card in cards])


def cards2str(cards):
    response = ''
    for card in cards:
        if card.rank == '':
            response += card.suit[0]
        else:
            response += card.rank
    return response


class LocalObjs(threading.local):
    def __init__(self):
        self.cached_candidate_cards = None
        self.cached_candidate_cards_dict = None
_local_objs = LocalObjs()


def contains_cards(candidate, target):
    # Cache candidate counts for speed
    if not _local_objs.cached_candidate_cards or _local_objs.cached_candidate_cards != candidate:
        _local_objs.cached_candidate_cards = candidate
        cards_dict = collections.defaultdict(int)
        for c in candidate:
            cards_dict[c] += 1
        _local_objs.cached_candidate_cards_dict = cards_dict
    cards_dict = _local_objs.cached_candidate_cards_dict
    if target == '':
        return True
    curr = target[0]
    cnt = 1
    for c in target[1:]:
        if c == curr:
            cnt += 1
        else:
            if cards_dict[curr] < cnt:
                return False
            curr = c
            cnt = 1
    if cards_dict[curr] < cnt:
        return False
    return True


def get_gt_cards(player, greater_player):
    gt_cards = ['pass']
    current_hand = cards2str(player.current_hand)
    target_cards = greater_player.played_cards
    target_types = CARD_TYPE[0][target_cards]
    type_dict = {}
    for card_type, weight in target_types:
        if card_type not in type_dict:
            type_dict[card_type] = weight

    # If target is rocket, nothing can beat it
    if 'rocket' in type_dict:
        return gt_cards

    # Allow rocket always as an option (if present)
    type_dict['rocket'] = '-1'

    # If target isn't bomb/rocket, allow bombs too
    if 'bomb' not in type_dict:
        type_dict['bomb'] = '-1'

    for card_type, weight in type_dict.items():
        candidate = TYPE_CARD[card_type]
        # find strictly larger weights (or any for rocket/bomb if weight is -1)
        for can_weight, cards_list in candidate.items():
            if int(can_weight) > int(weight):
                for cards in cards_list:
                    if cards not in gt_cards and contains_cards(current_hand, cards):
                        gt_cards.append(cards)
    return gt_cards
