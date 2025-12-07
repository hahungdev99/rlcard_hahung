import rlcard
from rlcard.envs import make
from rlcard.agents.random_agent import RandomAgent


def main(num_episodes=5):
    env = make('doudizhu-easy')
    # agents = [RandomAgent(action_num=env.game.get_num_actions()) for _ in range(env.num_players)]
    # env.set_agents(agents)
    agent = RandomAgent(num_actions=env.game.get_num_actions())
    env.set_agents([agent for _ in range(env.num_players)])
    
    for ep in range(num_episodes):
        print('===== Episode', ep)
        trajectories, payoffs = env.run(is_training=False)
        for t, ts in enumerate(trajectories):
            print('--- Transition', t)
            for pid, tran in enumerate(ts):
                if tran is None:
                    continue
                s, a, r, s_next = tran
                print('P{}: action={}, reward={}'.format(pid, a, r))
        print('Payoffs:', payoffs)

if __name__ == '__main__':
    main()
