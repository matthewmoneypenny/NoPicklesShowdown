# This file/class was originally written by Claude and further modified by me.

from table_form_changes import FORM_CHANGES, BASE_FORMS
from game_state import ME, OPP
from calculations import stats_calc
from poke_env.data import GenData

class BattleMon:

    @classmethod
    def create_BattleMon(self, mon, weakness, movelist, side):

        species = mon.species
        if side == ME:
            stats = dict(mon.stats)
        else:
            stats = stats_calc(mon.species, [85, 85, 85, 85, 85, 85], [31, 31, 31, 31, 31, 31], mon.level, "serious", GenData.from_gen(9))
        level = mon.level
        moves = movelist
        boosts = dict(mon.boosts)        
        base = BASE_FORMS.get(species, species)

        if side == ME: # Current HP FIX TO CHECK FOR OPP or MY CALCULATION OF HP
            hp = mon.current_hp
        else:
            hp = mon.current_hp_fraction * stats["hp"] # opp from mine?

        if mon.type_2:
            types = (mon.type_1.name, mon.type_2.name)
        else:
            types = (mon.type_1.name,)

        status = mon.status

        return (BattleMon(species, stats, weakness, level, moves, boosts, base, hp, types, status))
    

    def __init__(self, species, stats, weakness, level, moveset, boosts, base, hp, types, status):

        self.species = species
        self.stats = stats            # {"hp":357, "atk":296, ...}
        self.weakness = weakness      # Pull from type_chart
        self.level = level
        self.moveset = moveset        # Friendly = 4 moves, enemy = randbat movelist
        self.base = base
        self.hp = hp
        self.types = types
        self.status = status          #enumerations: BRN, PAR, SLP, FRZ, PSN, TOX, FNT
        self.boosts = boosts

    def copy(self):

        return BattleMon(
            self.species,
            self.stats,
            self.weakness,
            self.level,
            self.moveset,
            dict(self.boosts),
            self.base,
            self.hp,
            self.types,
            self.status,
        )
