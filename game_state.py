ME = 0
OPP = 1

class State:

    def __init__(self, battle):

        self.turn_counter = battle.turn
        self.sets = [{}, {}]
        self.active = list([battle.active_pokemon, battle.opponent_active_pokemon])
        self.weather = dict(battle.weather) # dictionary with Weather: Turn_Start
        self.fields = dict(battle.fields) # Terrain, Trick Room as Field.TRICK_ROOM, Field.ELECTRIC_TERRAIN)
        self.side_conditions = dict(battle.side_conditions) # reflect, light screen, spikes, etc. as number of (amount)
