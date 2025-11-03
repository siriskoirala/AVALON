import random

class Player:
    def __init__(self, name):
        self.name = name
        self.role = None
        self.is_ai = False

    def to_dict(self):
        return {"name": self.name, "role": self.role, "ai": self.is_ai}

class AIPlayer(Player):
    def __init__(self, name):
        super().__init__(name)
        self.is_ai = True

    def decide_vote(self, game_state):
        return random.choice(["approve", "reject"])

    def decide_action(self):
        if self.role in ["Servant", "Merlin", "Percival"]:
            return "success"
        return random.choice(["success", "fail"])

