import random

ROLES = ["Merlin", "Assassin", "Percival", "Morgana", "Servant"]

def assign_roles(players):
    random.shuffle(players)
    for i, p in enumerate(players):
        p.role = ROLES[i % len(ROLES)]

