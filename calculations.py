import random
import poke_env
from math import floor
from table_random_sets import RANDOM_SETS
from poke_env.battle import Status
from poke_env.battle import Weather

STAGE_MULT = {-6: 2/8, -5: 2/7, -4: 2/6, -3: 2/5, -2: 2/4, -1: 2/3,
               0: 1.0, 1: 3/2, 2: 2.0, 3: 5/2, 4: 3.0, 5: 7/2, 6: 4.0}  


def stats_calc(species, evs, ivs, level, nature, GenData):

    stat_list = ("hp", "atk", "def", "spa", "spd", "spe")
    calc = poke_env.stats.compute_raw_stats(species, evs, ivs, level, nature, GenData)
    calc_dict = dict(zip(stat_list, calc))

    return calc_dict # as dictionary, poke_env returns a list from the calc



def boost_stats(mon):

    stat_list = ("hp", "atk", "def", "spa", "spd", "spe")

        # boosted stats here  

    boosted = {}

    for stat in stat_list:
        if stat == "hp":
            boosted[stat] = mon.stats[stat]
        else:
            multiplier = STAGE_MULT[mon.boosts[stat]]
            boosted[stat] = floor(mon.stats[stat] * multiplier)

    return boosted



def damage(battle, attacking_mon, defending_mon, move):

    # poke_env.calc.damage_calc_gen9.calculate_damage(attacker_identifier, defender_identifier, move, battle, is_critical=False)

    critical_chance = 1 / 24
    critical_damage = 1.5

    """if move or stats are different:
        checkstatsagain (or have something else change stats elsewhere)"""

    """set up 'other' checker"""

    """set up terrarin checker"""

    """set up immunity checker, somewhere before accuracy check. probable need to reorganize everything."""

    stab = 1.0
    critical = 1.0
    weather = 1.0

    move_name = move.type.name
    move_category = move.category.name

    if battle.weather:


        if Weather.SUNNYDAY in battle.weather:
            if move_name == "FIRE":
                weather = 1.5
            if move_name == "WATER":
                weather = 0.5


        elif Weather.RAINDANCE in battle.weather:
            if move_name == "WATER":
                weather = 1.5
            if move_name == "FIRE":
                weather = 0.5

    if move_name in attacking_mon.types:
        stab = 1.5

    burn = 1.0
    if attacking_mon.status == Status.BRN:
        if move_category == "PHYSICAL":
            burn = 0.5

    effectiveness = defending_mon.weakness[move_name]

    typing = stab * effectiveness

    level = attacking_mon.level

    if (random.randrange(100) + 1) / 100 > move.accuracy:
        '''MISS'''
        return 0 # if statement checking for miss in main bot function
        

    #random_roll = (85 + int(random.random() * 16))/100  # fix: right now max roll is 101 ?
                                                        # Split into killing and non-killing rolls

    random_roll = 1 # random should be done on rollouts

    attacker_boosted_stats = boost_stats(attacking_mon)
    defender_boosted_stats = boost_stats(defending_mon)

    if random.random() < critical_chance:
        critical = critical_damage

        if move_category == "PHYSICAL":
            attack = max(attacker_boosted_stats['atk'], attacking_mon.stats['atk'])
            defense = min(defender_boosted_stats['def'], defending_mon.stats['def'])

        elif move_category == "SPECIAL":
            attack = max(attacker_boosted_stats['spa'], attacking_mon.stats['spa'])
            defense = min(defender_boosted_stats['spd'], defending_mon.stats['spd'])

        else:
            return 0

    else:
        if move_category == "PHYSICAL":
            attack = attacker_boosted_stats['atk']
            defense = defender_boosted_stats['def']

        elif move_category == "SPECIAL":
            attack = attacker_boosted_stats['spa']
            defense = defender_boosted_stats['spd']

            '''status/etc.'''
        else: 
            return 0 

    damage_dealt = max(1, floor((floor(floor(floor((2 * level / 5) + 2) * move.base_power * attack / defense) / 50) + 2) * typing * critical * random_roll * burn * weather)) # * other 
                                                                                                    
    return damage_dealt                                                                             