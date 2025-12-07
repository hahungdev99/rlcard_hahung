from collections import Counter, OrderedDict
import numpy as np

from rlcard.envs import Env

class DoudizhuEasyEnv(Env):
    ''' Simplified Doudizhu (Easy) Environment '''
    def __init__(self, config):
        from rlcard.games.doudizhu_easy.utils import ACTION_2_ID, ID_2_ACTION
        from rlcard.games.doudizhu_easy.utils import cards2str, cards2str_with_suit
        from rlcard.games.doudizhu_easy import Game
        self._cards2str = cards2str
        self._cards2str_with_suit = cards2str_with_suit
        self._ACTION_2_ID = ACTION_2_ID
        self._ID_2_ACTION = ID_2_ACTION
        self.name = 'doudizhu-easy'
        self.game = Game()
        super().__init__(config)
        # landlord obs: 18 + 18 + 18 + 162 + 18 + 18 + 5 + 5 = 262
        # peasant  obs: 18 + 18 + 18 + 162 + 18 + 18 + 18 + 18 + 8 + 5 = 309
        self.state_shape = [[262], [309], [309]]
        self.action_shape = [[18] for _ in range(self.num_players)]

    def reset(self): # Khởi tạo ván 
        state, player_id = self.game.init_game() # Tự động pass nếu chỉ còn 'pass' (để tránh legal_actions rỗng) 
        state, player_id = self._auto_pass_if_needed(state, player_id) # Trả về extracted state + player 
        return self._extract_state(state), player_id

    def step(self, action, raw_action=False): # Giải mã action id nếu cần 
        if not raw_action:
            action = self._decode_action(action) # Thực hiện bước 
            next_state, player_id = self.game.step(action) # Tự động pass nếu chỉ còn 'pass' 
        next_state, player_id = self._auto_pass_if_needed(next_state, player_id) 
        return self._extract_state(next_state), player_id

    def _auto_pass_if_needed(self, state, player_id): # Nếu chỉ có 'pass' là hợp lệ (hoặc legal_actions sẽ rỗng vì ta không map pass), # tự động step('pass') cho đến khi gặp state có hành động thực tế, hoặc ván kết thúc 
        while True: 
            if self.game.is_over(): 
                break 
            actions = state.get('actions', []) 
            only_pass = (len(actions) == 1 and actions[0] == 'pass') 
            if only_pass: 
                state, player_id = self.game.step('pass') 
            continue 
            break 
        return state, player_id

    def _extract_state(self, state):
        current_hand = _cards2array_easy(state['current_hand'])
        others_hand = _cards2array_easy(state['others_hand'])

        last_action = ''
        if len(state['trace']) != 0:
            if state['trace'][-1][1] == 'pass':
                last_action = state['trace'][-2][1]
            else:
                last_action = state['trace'][-1][1]
        last_action = _cards2array_easy(last_action)

        last_9_actions = _action_seq2array_easy(_process_action_seq(state['trace']))

        if state['self'] == 0:  # landlord
            landlord_up_played_cards = _cards2array_easy(state['played_cards'][2])
            landlord_down_played_cards = _cards2array_easy(state['played_cards'][1])
            landlord_up_num_cards_left = _get_one_hot_array(state['num_cards_left'][2], 5)
            landlord_down_num_cards_left = _get_one_hot_array(state['num_cards_left'][1], 5)
            obs = np.concatenate((current_hand,
                                  others_hand,
                                  last_action,
                                  last_9_actions,
                                  landlord_up_played_cards,
                                  landlord_down_played_cards,
                                  landlord_up_num_cards_left,
                                  landlord_down_num_cards_left))
        else:
            landlord_played_cards = _cards2array_easy(state['played_cards'][0])
            for i, action in reversed(state['trace']):
                if i == 0:
                    last_landlord_action = action
                    break
            last_landlord_action = _cards2array_easy(last_landlord_action)
            landlord_num_cards_left = _get_one_hot_array(state['num_cards_left'][0], 8)

            teammate_id = 3 - state['self']
            teammate_played_cards = _cards2array_easy(state['played_cards'][teammate_id])
            last_teammate_action = 'pass'
            for i, action in reversed(state['trace']):
                if i == teammate_id:
                    last_teammate_action = action
                    break
            last_teammate_action = _cards2array_easy(last_teammate_action)
            teammate_num_cards_left = _get_one_hot_array(state['num_cards_left'][teammate_id], 5)
            obs = np.concatenate((current_hand,
                                  others_hand,
                                  last_action,
                                  last_9_actions,
                                  landlord_played_cards,
                                  teammate_played_cards,
                                  last_landlord_action,
                                  last_teammate_action,
                                  landlord_num_cards_left,
                                  teammate_num_cards_left))

        extracted_state = OrderedDict({'obs': obs, 'legal_actions': self._get_legal_actions()})
        extracted_state['raw_obs'] = state
        extracted_state['raw_legal_actions'] = [a for a in state['actions']]
        extracted_state['action_record'] = self.action_recorder
        return extracted_state

    def get_payoffs(self):
        return self.game.judger.judge_payoffs(self.game.round.landlord_id, self.game.winner_id)

    def _decode_action(self, action_id):
        return self._ID_2_ACTION[action_id]

    # def _get_legal_actions(self):
    #     legal_actions = self.game.state['actions']
    #     legal_actions = {self._ACTION_2_ID[action]: _cards2array_easy(action) for action in legal_actions}
    #     return legal_actions
    
    def _get_legal_actions(self):
        legal_actions = self.game.state['actions'] 
        legal_actions = {self._ACTION_2_ID[action]: _cards2array_easy(action) for action in legal_actions if action != 'pass'}
        return legal_actions

    def get_perfect_information(self):
        state = {}
        state['hand_cards_with_suit'] = [self._cards2str_with_suit(player.current_hand) for player in self.game.players]
        state['hand_cards'] = [self._cards2str(player.current_hand) for player in self.game.players]
        state['trace'] = self.game.state['trace']
        state['current_player'] = self.game.round.current_player
        state['legal_actions'] = self.game.state['actions']
        return state

    def get_action_feature(self, action):
        return _cards2array_easy(self._decode_action(action))

# Mapping ranks for 18-d encode
Card2ColumnEasy = {'2': 0, '3': 1, '4': 2, '5': 3}

NumOnes2Array = {0: np.array([0, 0, 0, 0], dtype=np.int8),
                 1: np.array([1, 0, 0, 0], dtype=np.int8),
                 2: np.array([1, 1, 0, 0], dtype=np.int8),
                 3: np.array([1, 1, 1, 0], dtype=np.int8),
                 4: np.array([1, 1, 1, 1], dtype=np.int8)}

def _cards2array_easy(cards):
    if cards == 'pass':
        return np.zeros(18, dtype=np.int8)
    matrix = np.zeros([4, 4], dtype=np.int8)  # 4 copies max for ranks 2..5
    jokers = np.zeros(2, dtype=np.int8)
    if isinstance(cards, str):
        counter = Counter(cards)
        for card, num_times in counter.items():
            if card == 'B':
                jokers[0] = 1
            elif card == 'R':
                jokers[1] = 1
            else:
                matrix[:, Card2ColumnEasy[card]] = NumOnes2Array[num_times]
    else:
        # when cards is '' (empty string)
        pass
    return np.concatenate((matrix.flatten('F'), jokers))

def _get_one_hot_array(num_left_cards, max_num_cards):
    one_hot = np.zeros(max_num_cards, dtype=np.int8)
    # clamp
    num_left_cards = max(1, min(num_left_cards, max_num_cards))
    one_hot[num_left_cards - 1] = 1
    return one_hot

def _action_seq2array_easy(action_seq_list):
    action_seq_array = np.zeros((len(action_seq_list), 18), np.int8)
    for row, cards in enumerate(action_seq_list):
        action_seq_array[row, :] = _cards2array_easy(cards)
    action_seq_array = action_seq_array.flatten()
    return action_seq_array

def _process_action_seq(sequence, length=9):
    sequence = [action[1] for action in sequence[-length:]]
    if len(sequence) < length:
        empty_sequence = ['' for _ in range(length - len(sequence))]
        empty_sequence.extend(sequence)
        sequence = empty_sequence
    return sequence
