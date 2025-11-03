import random
from .roles import assign_roles

class Game:
    def __init__(self):
        self.players = []
        self.started = False
        self.round = 1
        self.current_team = []
        self.votes = {}
        self.mission_results = []
        self.phase = "lobby"

    def add_player(self, player):
        if not self.started:
            self.players.append(player)

    def start(self):
        self.started = True
        assign_roles(self.players)
        self.phase = "propose_team"

    def propose_team(self, proposer, team):
        self.current_team = team
        self.phase = "voting"
        return self.to_dict()

    def vote_team(self, player_name, vote):
        self.votes[player_name] = vote
        if len(self.votes) == len(self.players):
            approvals = sum(v == "approve" for v in self.votes.values())
            if approvals > len(self.players) / 2:
                self.phase = "mission"
            else:
                self.phase = "propose_team"
            self.votes.clear()
        return self.to_dict()

    def mission_action(self, player_name, action):
        for p in self.players:
            if p.name == player_name:
                p.last_action = action
        if all(hasattr(p, 'last_action') for p in self.current_team):
            fails = sum(p.last_action == "fail" for p in self.current_team)
            self.mission_results.append("fail" if fails else "success")
            for p in self.current_team:
                del p.last_action
            self.round += 1
            self.phase = "propose_team"
        return self.to_dict()

    def to_dict(self):
        return {
            "phase": self.phase,
            "players": [p.to_dict() for p in self.players],
            "round": self.round,
            "team": [p.name for p in self.current_team],
            "votes": self.votes,
            "missions": self.mission_results
        }

