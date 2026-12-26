from poke_env import Player
from poke_env.battle import Move, Pokemon
from poke_env.data import GenData
from calculations import damage, boost_stats, stats_calc
from table_random_sets import RANDOM_SETS
from table_form_changes import BASE_FORMS
import calculations
from pokemon import BattleMon
from game_state import State
import traceback
import random
from game_state import ME, OPP

'''to commit:
git add .
git commit -m "description"
git push'''


class monte_carlo_bot(Player):

    def __init__(self, *args, **kwargs): # runs before battle is created by penv
        super().__init__(*args, **kwargs)
        self.state = None
        self.battle_tag = None
        

    def setup(self, battle): # init

        self.state = State(battle)
        self.state.sets[ME] = {}
        self.state.sets[OPP] = {}
        self.WEAKNESS_CHART = GenData.from_gen(9).type_chart

        for mon in battle.team.values():

            if mon.type_2 is None:
                weakness =  dict(self.WEAKNESS_CHART[mon.type_1.name])

            else:
                type_1 = self.WEAKNESS_CHART[mon.type_1.name]
                type_2 = self.WEAKNESS_CHART[mon.type_2.name]
                weakness = {type: type_1[type] * type_2[type] for type in type_1}

            movelist = list(mon.moves.values())
            movelist = tuple(movelist)

            self.state.sets[ME][BASE_FORMS.get(mon.species, mon.species)] = BattleMon.create_BattleMon(mon, weakness, movelist, ME)

        self.state.battle_tag = battle.battle_tag 

        return


    def choose_move(self, battle): # goes over all choices, rollouts, and averages the scores from evaluate

        try:

            if self.state is None:
                self.setup(battle)

            if self.state.battle_tag != battle.battle_tag:
                self.setup(battle)

            self.refresh(battle) # resets to data from the game after the turn is over

            my_active = self.state.sets[ME][self.base_lookup(battle.active_pokemon.species)]

            opp_active = self.state.sets[OPP][self.base_lookup(battle.opponent_active_pokemon.species)]

            move_list = battle.valid_orders # create_order(move, terastallize = True for Tera)... Also battle.force_switch and battle.trapped are booleans to check for

            if battle.force_switch:
                opp_possible_moves = list([None])
            else:
                opp_possible_moves = list(opp_active.moveset)

                for mon in self.state.sets[OPP].values():

                    if mon.hp > 0:
                        if mon is not opp_active:
                            opp_possible_moves.append(mon)

            opp_possible_moves = tuple(opp_possible_moves)

            if not move_list:
                return self.choose_random_move(battle)

            highest_score = float("-inf")

            for action in move_list:

                x = 0
                action_evaluation_sum = 0

                while x < 100:

                    opp_action = random.choice(opp_possible_moves)
                    action_evaluation = self.simulate(battle, action, opp_action, my_active, opp_active)
                    action_evaluation_sum += action_evaluation
                    x = x + 1

                action_evaluation_average = action_evaluation_sum / 100

                if action_evaluation_average > highest_score:
                    highest_score = action_evaluation_average
                    best_action = action
            
            # best_action = max(evaluation, key=evaluation.get)      

        except Exception:
            traceback.print_exc()
            self.error_count = getattr(self, "error_count", 0) + 1
            return self.choose_random_move(battle)
        
        print(battle.turn)
        return best_action
    

    def simulate(self, battle, my_order, opp_action, my_active, opp_active):

        my_action = my_order.order
        
        actives = self.do_switch(my_action, opp_action, my_active, opp_active)

        if actives:
            my_active = actives[ME]
            opp_active = actives[OPP]

        future_my_sets = dict()
        future_opp_sets = dict()
        future_sets = (future_my_sets, future_opp_sets)

        for mon in self.state.sets[ME].values():
            future_my_sets[mon.base] = mon.copy()

        for mon in self.state.sets[OPP].values():
            future_opp_sets[mon.base] = mon.copy()

        if my_active.stats["spe"] > opp_active.stats["spe"]:
            attacker = future_my_sets[self.base_lookup(my_active.species)]
            defender = future_opp_sets[self.base_lookup(opp_active.species)]
            action = my_action
            second_action = opp_action

        else:
            attacker = future_opp_sets[self.base_lookup(opp_active.species)]
            defender = future_my_sets[self.base_lookup(my_active.species)]
            action = opp_action
            second_action = my_action
        
        # Form changes check here? in refresh? including item change checks?
        if isinstance(action, Move):
            damage_dealt = damage(battle, attacker, defender, action)

            # add check to see if this damage calc has been done before?

            defender.hp = defender.hp - damage_dealt # this is the mon who just defended's hp

            if defender.hp <= 0: # if next attacker is dead, no need to calc damage again
                return self.evaluate(battle, future_sets, my_active, opp_active)

            # phase two of the turn

            # Need to add recoil checks
        if isinstance(second_action, Move):
            damage_dealt = damage(battle, defender, attacker, second_action)
            attacker.hp = attacker.hp - damage_dealt

        return self.evaluate(battle, future_sets, my_active, opp_active)

    def evaluate(self, battle, future_sets, my_active, opp_active):

        my_active = future_sets[ME][self.base_lookup(my_active.species)]
        opp_active = future_sets[OPP][self.base_lookup(opp_active.species)]

        # remaining mons

        "Fainted mon scoring"

        remaining_mons = 0

        for mon in future_sets[ME].values():
            if mon.hp <= 0:
                remaining_mons -= 100
            else:    
                remaining_mons += 150 * (mon.hp / mon.stats["hp"])

        for mon in future_sets[OPP].values():
            if mon.hp <= 0:
                remaining_mons += 100
            else:
                remaining_mons -= 150 * (mon.hp / mon.stats["hp"])


        # active matchup

        "Alive mons check"

        if my_active.hp <= 0 or opp_active.hp <= 0:
            active_matchup = 0
        else:

            "Speed check"

            speed_check = 0

            if boost_stats(my_active)["spe"] > boost_stats(opp_active)["spe"]:
                speed_check += 20
            elif boost_stats(my_active)["spe"] < boost_stats(opp_active)["spe"]:
                speed_check -= 20

            "Type check"

            type_check = 0

            for move in my_active.moveset:
                if opp_active.weakness[move.type.name] >= 2.0 and move.base_power > 0:
                    type_check += 20
                    break

            for move in opp_active.moveset:
                if my_active.weakness[move.type.name] >= 2.0 and move.base_power > 0:
                    type_check -= 20
                    break

            if type_check > 0:
                if speed_check > 0:
                    type_check *= 1.2
                    

            if type_check < 0:
                if speed_check < 0:
                    type_check *= 1.2        

            "Total active matchup"

            active_matchup = speed_check + type_check
        
        # final evaluation formula
                
        score = remaining_mons + active_matchup

        return score

    def do_switch(self, my_action, opp_action, my_active, opp_active):

        if isinstance(my_action, Pokemon):
            if isinstance(opp_action, BattleMon):
                if my_active.stats["spe"] > opp_active.stats["spe"]: # Need to add trick room check
                    my_active = self.state.sets[ME][self.base_lookup(my_action.species)]
                    opp_active = self.state.sets[OPP][self.base_lookup(opp_action.species)]
                else:
                    opp_active = self.state.sets[OPP][self.base_lookup(opp_action.species)]
                    my_active = self.state.sets[ME][self.base_lookup(my_action.species)]
            else:
                my_active = self.state.sets[ME][self.base_lookup(my_action.species)]

        elif isinstance(opp_action, BattleMon):
            opp_active = self.state.sets[OPP][self.base_lookup(opp_action.species)]

        return (my_active, opp_active)

    def refresh(self, battle):

        self.state.turn_counter = battle.turn

        for identifier, mon in battle.opponent_team.items():
            if BASE_FORMS.get(mon.species, mon.species) not in self.state.sets[OPP]:

                if mon.type_2 is None:
                    weakness =  dict(self.WEAKNESS_CHART[mon.type_1.name])

                else:
                    type_1 = self.WEAKNESS_CHART[mon.type_1.name]
                    type_2 = self.WEAKNESS_CHART[mon.type_2.name]
                    weakness = {type: type_1[type] * type_2[type] for type in type_1}

                movelist_raw = set()
                movelist = list()

                for random_set in RANDOM_SETS[self.base_lookup(mon.species)].sets:
                    movelist_raw.update(random_set.movepool)

                for move in movelist_raw:
                    movelist.append(Move(move, gen=9))

                movelist = tuple(movelist)

                self.state.sets[OPP][BASE_FORMS.get(mon.species, mon.species)] = BattleMon.create_BattleMon(mon, weakness, movelist, OPP)                                                 

        for mon in battle.team.values():
            self.state.sets[ME][self.base_lookup(mon.species)].hp = mon.current_hp

        for mon in battle.opponent_team.values():
            self.state.sets[OPP][self.base_lookup(mon.species)].hp = mon.current_hp_fraction * self.state.sets[OPP][self.base_lookup(mon.species)].stats["hp"]

        self.state.active[ME] = self.base_lookup(battle.active_pokemon.species)
        self.state.active[OPP] = self.base_lookup(battle.opponent_active_pokemon.species)

        return


    def base_lookup(self, species):
        return BASE_FORMS.get(species, species)