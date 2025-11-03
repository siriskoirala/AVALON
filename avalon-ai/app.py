import os
import random
import time
from threading import Lock

from flask import Flask, render_template, request
from flask_socketio import SocketIO, emit
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = "avalon_secret"
socketio = SocketIO(app, cors_allowed_origins="*")

OPENROUTER_KEY = os.getenv("OPENROUTER_API_KEY")

players = []

TEAM_SIZES = {
    5: [2, 3, 2, 3, 3],
    6: [2, 3, 4, 3, 4],
    7: [2, 3, 3, 4, 4],
    8: [3, 4, 4, 5, 5],
    9: [3, 4, 4, 5, 5],
    10: [3, 4, 4, 5, 5],
}

ROLE_ALIGNMENT = {
    "Merlin": "Good",
    "Percival": "Good",
    "Servant": "Good",
    "Assassin": "Evil",
    "Morgana": "Evil",
}

DISCUSSION_SECONDS = 40

MISSION_STAGE_CONFIG = {}

MISSION_STAGE_CONFIG["icebreaker"] = {
    "label": "Mission 1 - Icebreaker",
    "neutral": {
        "default": [
            "It is early days, keep it loose and gather data.",
            "We barely know anything yet, treat this as a warm up run.",
            "Feels like an icebreaker mission, so I am not stressing yet.",
        ],
        "merlin": [
            "I will pretend I am guessing like everyone else for now.",
        ],
        "assassin": [
            "I am sitting back and studying the table on this opener.",
        ],
    },
    "analysis_prompts": {
        "default": [
            "Success or fail on the opener gives us the first breadcrumb.",
        ],
    },
    "suspicion_lines": {
        "default": [
            "{target} feels like too bold of a pick this quick.",
            "I would rather let {target} wait a round before we dial them in.",
        ],
        "merlin": [
            "Something about {target} makes me want to hold them back for a beat.",
        ],
        "assassin": [
            "If {target} jumps in immediately I am noting how they play it.",
        ],
    },
    "trust_lines": {
        "default": [
            "{target} gave me decent lobby vibes, so I am fine giving them a spin.",
            "I am fine letting {target} prove themselves on an opener.",
        ],
        "merlin": [
            "{target} felt grounded, I would try them once without blinking.",
        ],
        "percival": [
            "{target} seems like a safe early anchor.",
        ],
    },
    "callouts": {
        "default": [
            "{target}, toss a light read out there, any gut lean?",
            "{target}, humor me with a quick pick so we keep it moving.",
        ],
        "merlin": [
            "{target}, help me sell a safe opener before time runs out.",
        ],
    },
    "vote_reasons": {
        "approve": {
            "default": [
                "Looks harmless enough, approving keeps the data flowing.",
                "I will approve, early missions are for information.",
            ],
        },
        "reject": {
            "default": [
                "Rejecting just to keep us from sleepwalking through this.",
                "I will pass on this lineup, even openers should feel deliberate.",
            ],
        },
    },
    "suspicion_threshold": 1.7,
    "trust_threshold": 1.1,
    "suspicion_thresholds": {"assassin": 1.4, "merlin": 1.8},
    "trust_thresholds": {"merlin": 0.9, "percival": 1.0},
    "risk_threshold": 0.9,
    "approval_threshold": -0.6,
    "risk_thresholds": {"merlin": 0.95, "servant": 0.85},
    "approval_thresholds": {"merlin": -0.7, "percival": -0.5},
    "vote_bias": {"default": 0.6, "merlin": 0.65, "servant": 0.6},
    "evil_sabotage": 0.12,
    "evil_sabotage_adjustments": {"assassin": -0.04, "morgana": 0.02},
    "evil_vote": {
        "default": {"approve_bias": 0.85, "reject_if_risk_over": 1.8},
        "assassin": {"approve_bias": 0.9},
    },
    "discussion_messages": {
        "proposal": (5, 6),
        "vote": (4, 5),
    },
    "discussion_interval": {
        "proposal": (5.0, 8.0),
        "vote": (4.0, 6.5),
    },
    "start_delay": {
        "proposal": (1.5, 3.0),
        "vote": (1.0, 2.0),
    },
}

MISSION_STAGE_CONFIG["early_logic"] = {
    "label": "Mission 2 - Early Logic",
    "neutral": {
        "default": [
            "We at least have mission one to chew on now.",
            "Lean on the first success without getting lazy.",
            "Mix familiar and fresh faces to test the waters.",
        ],
        "merlin": [
            "I will frame this like simple deduction and not insider knowledge.",
        ],
        "percival": [
            "I am tracking who felt confident after that first mission.",
        ],
    },
    "analysis_prompts": {
        "default": [
            "Mission one succeeded, so we can keep one slot and audition another.",
            "Success gives us a baseline, now we poke at the edges.",
        ],
    },
    "suspicion_lines": {
        "default": [
            "If {target} dodges being tested again that will bug me.",
            "We should not crown {target} good off one smooth mission.",
        ],
        "merlin": [
            "I am gently side eyeing {target}; something felt off in their recap.",
        ],
    },
    "trust_lines": {
        "default": [
            "Since {target} rode a success I am okay keeping them once more.",
            "{target} handled the opener fine, I would recycle them with a tweak.",
        ],
        "servant": [
            "{target} felt genuine after the first mission debrief.",
        ],
    },
    "callouts": {
        "default": [
            "{target}, who from the first team do you still trust?",
            "{target}, give me one person you would swap in or out.",
        ],
        "merlin": [
            "{target}, justify keeping that first mission core.",
        ],
    },
    "vote_reasons": {
        "approve": {
            "default": [
                "I am fine approving, this still leans on the successful combo.",
                "Approve for now, the mix keeps our info flowing.",
            ],
            "merlin": [
                "Approve because the numbers line up well enough.",
            ],
        },
        "reject": {
            "default": [
                "Rejecting because we need a different read before it is too late.",
                "I will reject, this feels too safe.",
            ],
        },
    },
    "suspicion_threshold": 1.35,
    "trust_threshold": 0.95,
    "suspicion_thresholds": {"merlin": 1.45, "assassin": 1.2},
    "trust_thresholds": {"percival": 0.9},
    "risk_threshold": 0.7,
    "approval_threshold": -0.45,
    "risk_thresholds": {"merlin": 0.75, "servant": 0.65},
    "approval_thresholds": {"merlin": -0.5},
    "vote_bias": {"default": 0.55, "merlin": 0.6, "servant": 0.52},
    "evil_sabotage": 0.3,
    "evil_sabotage_adjustments": {"assassin": -0.02, "morgana": 0.03},
    "evil_vote": {
        "default": {"approve_bias": 0.65, "reject_if_risk_over": 1.4, "approve_if_risk_under": -0.2},
        "assassin": {"approve_bias": 0.7},
    },
    "discussion_messages": {
        "proposal": (6, 8),
        "vote": (5, 6),
    },
    "discussion_interval": {
        "proposal": (5.5, 8.5),
        "vote": (4.5, 7.0),
    },
    "start_delay": {
        "proposal": (1.8, 3.2),
        "vote": (1.2, 2.2),
    },
}

MISSION_STAGE_CONFIG["mid_turn"] = {
    "label": "Mission 3 - Mid Game Turning Point",
    "neutral": {
        "default": [
            "We have enough history to start drawing real lines now.",
            "We cannot ignore the mission trail, patterns are forming.",
            "Interrogate the fail without tunneling on one person.",
        ],
        "merlin": [
            "I need to look uncertain even if I see the story forming.",
        ],
        "assassin": [
            "I am cataloging who sounds too confident about the fail.",
        ],
    },
    "analysis_prompts": {
        "default": [
            "Mission history says the failed group needs scrutiny without panic.",
            "Two missions in means logic trees matter, map them out.",
        ],
    },
    "suspicion_lines": {
        "default": [
            "If {target} was on the fail we need to stress test them now.",
            "{target} keeps slipping into dangerous teams, I do not love it.",
        ],
        "merlin": [
            "On paper {target} is the common thread, I am trying not to overplay it.",
        ],
        "assassin": [
            "{target} handled that fail chatter too smoothly for my taste.",
        ],
    },
    "trust_lines": {
        "default": [
            "{target} backed the clean team so I lean on them.",
            "I keep seeing consistent logic from {target}; that earns a slot.",
        ],
        "percival": [
            "{target} matches what I expect from Merlin or a good ally.",
        ],
    },
    "callouts": {
        "default": [
            "{target}, walk me through your blame tree from that fail.",
            "{target}, if not them who do you pin the fail on?",
        ],
        "assassin": [
            "{target}, you sounded sure before, double down for me.",
        ],
    },
    "vote_reasons": {
        "approve": {
            "default": [
                "Approve from me, the logic threads line up with past success.",
                "I will approve, this mix clears the loudest accusations.",
            ],
            "merlin": [
                "Approve because the numbers keep the suspect pairing apart.",
            ],
        },
        "reject": {
            "default": [
                "Rejecting, it still leaves the fail duo untouched.",
                "I vote no, this team does not answer mission two questions.",
            ],
            "assassin": [
                "Reject, I want to see which Merlin replacement you pitch next.",
            ],
        },
    },
    "suspicion_threshold": 1.1,
    "trust_threshold": 0.85,
    "suspicion_thresholds": {"merlin": 1.15, "assassin": 1.0},
    "trust_thresholds": {"percival": 0.8},
    "risk_threshold": 0.55,
    "approval_threshold": -0.35,
    "risk_thresholds": {"merlin": 0.6, "servant": 0.5},
    "approval_thresholds": {"merlin": -0.4},
    "vote_bias": {"default": 0.5, "merlin": 0.55, "servant": 0.48},
    "evil_sabotage": 0.55,
    "evil_sabotage_adjustments": {"assassin": 0.05, "morgana": 0.03},
    "evil_vote": {
        "default": {"approve_bias": 0.45, "reject_if_risk_over": 1.0, "approve_if_risk_under": -0.1},
        "assassin": {"approve_bias": 0.4},
    },
    "discussion_messages": {
        "proposal": (7, 9),
        "vote": (5, 7),
    },
    "discussion_interval": {
        "proposal": (5.5, 8.5),
        "vote": (4.5, 7.0),
    },
    "start_delay": {
        "proposal": (2.0, 3.5),
        "vote": (1.3, 2.4),
    },
}

MISSION_STAGE_CONFIG["high_tension"] = {
    "label": "Mission 4 - High Tension",
    "neutral": {
        "default": [
            "We are deep in crunch time, no sloppy teams.",
            "Lean hard on proven combinations now.",
            "Every pick here telegraphs our read going into endgame.",
        ],
        "merlin": [
            "I have to steer harder without waving a Merlin flag.",
        ],
        "assassin": [
            "I am listening for the voice that sounds too perfectly informed.",
        ],
    },
    "analysis_prompts": {
        "default": [
            "Three missions logged means the culprit pool is tight, use it.",
            "We cannot hand Evil another opening, lock the safest trio.",
        ],
    },
    "suspicion_lines": {
        "default": [
            "{target} keeps showing up before our fails, I am done giving passes.",
            "We cannot afford {target} on the field again after that record.",
        ],
        "merlin": [
            "If {target} stays in the rotation we are asking for another fail.",
        ],
        "morgana": [
            "Sure, blame {target}; it keeps everyone's eyes off the real issue.",
        ],
    },
    "trust_lines": {
        "default": [
            "{target} has the cleanest sheet, we anchor around them.",
            "If anyone deserves a slot now, it is {target}.",
        ],
        "percival": [
            "{target} still mirrors the real Merlin for me.",
        ],
    },
    "callouts": {
        "default": [
            "{target}, defend your pick like the game depends on it.",
            "{target}, who do you trust enough to bet the mission on?",
        ],
        "assassin": [
            "{target}, you are too calm, sell me the good plan you see.",
        ],
    },
    "vote_reasons": {
        "approve": {
            "default": [
                "I am approving, this mirrors the only stable success we have.",
                "Approve, the alternatives reintroduce the fail suspects.",
            ],
            "merlin": [
                "Approve because this keeps the entire suspect block sidelined.",
            ],
        },
        "reject": {
            "default": [
                "Reject, another fail here would lose the war.",
                "Reject, this still keeps the probable saboteur involved.",
            ],
            "morgana": [
                "Reject, if you are that sure prove you are not faking a Merlin act.",
            ],
        },
    },
    "suspicion_threshold": 0.95,
    "trust_threshold": 0.7,
    "suspicion_thresholds": {"merlin": 1.0, "assassin": 0.9},
    "trust_thresholds": {"percival": 0.65},
    "risk_threshold": 0.45,
    "approval_threshold": -0.2,
    "risk_thresholds": {"merlin": 0.5, "servant": 0.4},
    "approval_thresholds": {"merlin": -0.25},
    "vote_bias": {"default": 0.48, "merlin": 0.52, "servant": 0.45},
    "evil_sabotage": 0.72,
    "evil_sabotage_adjustments": {"assassin": 0.06, "morgana": 0.04},
    "evil_vote": {
        "default": {"approve_bias": 0.4, "reject_if_risk_over": 0.8, "approve_if_risk_under": -0.3},
        "assassin": {"approve_bias": 0.35},
    },
    "discussion_messages": {
        "proposal": (7, 9),
        "vote": (6, 7),
    },
    "discussion_interval": {
        "proposal": (5.5, 8.5),
        "vote": (4.5, 7.5),
    },
    "start_delay": {
        "proposal": (2.1, 3.6),
        "vote": (1.4, 2.6),
    },
}

MISSION_STAGE_CONFIG["finale"] = {
    "label": "Mission 5 - Final Judgment",
    "neutral": {
        "default": [
            "Last mission, every word points to a winner.",
            "We have to stitch the whole story together right now.",
            "No more hedging, nail down who you trust and why.",
        ],
        "merlin": [
            "I need to sound decisive without flashing a Merlin badge.",
        ],
        "percival": [
            "I will echo the real Merlin just enough to muddy the waters.",
        ],
        "assassin": [
            "I am weighing who carried the good team like they knew the script.",
        ],
    },
    "analysis_prompts": {
        "default": [
            "Review every mission and who pushed the right combo at the right time.",
            "Voting history plus tone tells the tale, make it explicit.",
        ],
    },
    "suspicion_lines": {
        "default": [
            "{target} defended every fail, I am done pretending that is fine.",
            "If {target} stays on the field we deserve to lose.",
        ],
        "assassin": [
            "{target}'s confidence screams Merlin to me, I am flagging it hard now.",
        ],
        "morgana": [
            "Funny how {target} suddenly sounds certain, maybe too certain.",
        ],
    },
    "trust_lines": {
        "default": [
            "{target} has the cleanest arc, I stake the game on them.",
            "If {target} were evil they would have spiked us already.",
        ],
        "percival": [
            "{target} still feels like the real Merlin, I am protecting that read.",
        ],
    },
    "callouts": {
        "default": [
            "{target}, justify your final three like the whole table depends on it.",
            "{target}, if we lose who will you blame? Say it now.",
        ],
        "assassin": [
            "{target}, your certainty is telling, prove you are not Merlin.",
        ],
    },
    "vote_reasons": {
        "approve": {
            "default": [
                "Approve from me, this is the only timeline that holds together.",
                "I approve because every other combo leaves a known saboteur in play.",
            ],
            "merlin": [
                "Approve, repeat the success and we win.",
            ],
        },
        "reject": {
            "default": [
                "Reject, this is exactly how Evil sneaks the last fail.",
                "Vote no, we are seconds from throwing the game.",
            ],
            "morgana": [
                "Reject, if you are Merlin keep talking so I can find you.",
            ],
        },
    },
    "suspicion_threshold": 0.8,
    "trust_threshold": 0.6,
    "suspicion_thresholds": {"merlin": 0.85, "assassin": 0.75},
    "trust_thresholds": {"percival": 0.55},
    "risk_threshold": 0.35,
    "approval_threshold": -0.15,
    "risk_thresholds": {"merlin": 0.4, "servant": 0.3},
    "approval_thresholds": {"merlin": -0.2},
    "vote_bias": {"default": 0.48, "merlin": 0.5, "servant": 0.45},
    "evil_sabotage": 0.88,
    "evil_sabotage_adjustments": {"assassin": 0.08, "morgana": 0.05},
    "evil_vote": {
        "default": {"approve_bias": 0.3, "reject_if_risk_over": 0.6, "approve_if_risk_under": -0.4},
        "assassin": {"approve_bias": 0.25},
    },
    "discussion_messages": {
        "proposal": (7, 9),
        "vote": (6, 8),
    },
    "discussion_interval": {
        "proposal": (5.5, 8.5),
        "vote": (4.5, 7.5),
    },
    "start_delay": {
        "proposal": (2.2, 3.8),
        "vote": (1.5, 2.6),
    },
}

DEFAULT_NEUTRAL_PROMPTS = [
    "We still have time, keep sharing reads.",
    "We need more signal than noise, keep talking.",
]

DEFAULT_ANALYSIS_LINES = [
    "We need to anchor our decisions in the mission history.",
]

DEFAULT_SUSPICION_LINES = [
    "{target} still makes me nervous after that last outcome.",
]

DEFAULT_TRUST_LINES = [
    "{target} feels like someone we can lean on for now.",
]

DEFAULT_CALLOUT_LINES = [
    "{target}, give me your quick take before we run out of time.",
]


def mission_stage():
    mission = max(1, game_state.get("mission", 1))
    if mission <= 1:
        return "icebreaker"
    if mission == 2:
        return "early_logic"
    if mission == 3:
        return "mid_turn"
    if mission == 4:
        return "high_tension"
    return "finale"


def stage_config(stage=None):
    return MISSION_STAGE_CONFIG.get(stage or mission_stage(), MISSION_STAGE_CONFIG["finale"])


def stage_lines(config, key, persona):
    bucket = config.get(key, {})
    lines = list(bucket.get("default", []))
    lines.extend(bucket.get(persona, []))
    return [line for line in lines if line]


def pick_line(options, **kwargs):
    usable = [line for line in options if line]
    if not usable:
        return None
    choice = random.choice(usable)
    try:
        return choice.format(**kwargs)
    except KeyError:
        return choice


def stage_threshold(config, base_key, persona, fallback):
    thresholds = config.get(f"{base_key}_thresholds", {})
    if persona in thresholds:
        return thresholds[persona]
    if config.get(f"{base_key}_threshold") is not None:
        return config[f"{base_key}_threshold"]
    return fallback


def stage_discussion_range(config, phase_key, setting, default_range):
    ranges = config.get(setting, {})
    return ranges.get(phase_key, default_range)


def stage_vote_policy(config, persona):
    bucket = config.get("evil_vote", {})
    return bucket.get(persona) or bucket.get("default", {})


def evil_sabotage_probability(player):
    config = stage_config()
    base = config.get("evil_sabotage", 0.6)
    persona = ai_persona(player)
    adjustments = config.get("evil_sabotage_adjustments", {})
    adjustment = adjustments.get(persona, 0.0)
    if persona == "assassin" and game_state.get("mission", 1) <= 2:
        adjustment -= 0.03
    if persona == "assassin" and game_state.get("mission", 1) >= 4:
        adjustment += 0.04
    return max(0.0, min(0.95, base + adjustment))


def default_game_state():
    return {
        "phase": "lobby",
        "status": "idle",  # idle, running, paused, ended
        "mission": 0,
        "leader_index": 0,
        "successes": 0,
        "fails": 0,
        "votes": {},
        "proposed_team": [],
        "history": [],
        "vote_order": [],
        "current_voter": None,
        "mission_actions": {},
        "rejections_in_row": 0,
        "max_rejections": 5,
        "winner": None,
        "assassin_target": None,
        "assassin_guessed": False,
        "phase_timer": None,
        "time_tracker": {"accumulated": 0.0, "running_since": None},
        "transcript": [],
        "extended_discussions": {"proposal": False, "vote": False},
    }

game_state = default_game_state()
vote_lock = Lock()
state_lock = Lock()


def _ensure_time_tracker():
    tracker = game_state.get("time_tracker")
    if not tracker:
        tracker = {"accumulated": 0.0, "running_since": None}
        game_state["time_tracker"] = tracker
    return tracker


def current_game_time_seconds():
    tracker = _ensure_time_tracker()
    total = tracker.get("accumulated", 0.0)
    running_since = tracker.get("running_since")
    if running_since:
        total += max(0.0, time.time() - running_since)
    return int(max(0.0, total))


def start_game_clock():
    tracker = _ensure_time_tracker()
    tracker["accumulated"] = 0.0
    tracker["running_since"] = time.time()


def pause_game_clock():
    tracker = _ensure_time_tracker()
    running_since = tracker.get("running_since")
    if running_since:
        tracker["accumulated"] = tracker.get("accumulated", 0.0) + max(0.0, time.time() - running_since)
        tracker["running_since"] = None


def resume_game_clock():
    tracker = _ensure_time_tracker()
    if not tracker.get("running_since"):
        tracker["running_since"] = time.time()


def stop_game_clock():
    pause_game_clock()


def start_phase_timer(seconds, label):
    game_state["phase_timer"] = {
        "label": label,
        "duration": seconds,
        "remaining": seconds,
        "ends_at": time.time() + seconds,
        "running": True,
    }


def pause_phase_timer():
    timer = game_state.get("phase_timer")
    if timer and timer.get("running"):
        remaining = max(0.0, timer.get("ends_at", time.time()) - time.time())
        timer["remaining"] = remaining
        timer["running"] = False
        timer.pop("ends_at", None)


def resume_phase_timer():
    timer = game_state.get("phase_timer")
    if timer and not timer.get("running"):
        remaining = timer.get("remaining", 0.0)
        timer["ends_at"] = time.time() + max(0.0, remaining)
        timer["running"] = True


def clear_phase_timer():
    game_state["phase_timer"] = None


def phase_timer_snapshot():
    timer = game_state.get("phase_timer")
    if not timer:
        return None
    if timer.get("running") and timer.get("ends_at"):
        remaining = max(0.0, timer["ends_at"] - time.time())
    else:
        remaining = max(0.0, timer.get("remaining", 0.0))
    return {
        "label": timer.get("label"),
        "seconds_remaining": int(remaining),
        "duration": timer.get("duration"),
    }


def discussion_duration(stage):
    base = DISCUSSION_SECONDS
    ext = game_state.setdefault("extended_discussions", {"proposal": False, "vote": False})
    mission = game_state.get("mission", 0)
    if stage == "proposal_discussion" and mission == 1 and not ext.get("proposal"):
        ext["proposal"] = True
        return DISCUSSION_SECONDS
    if stage == "vote_discussion" and mission == 1 and game_state.get("proposed_team") and not ext.get("vote"):
        ext["vote"] = True
        return DISCUSSION_SECONDS
    return base


def duration_text(seconds):
    seconds = int(seconds)
    if seconds % 60 == 0:
        minutes = seconds // 60
        if minutes == 1:
            return "1 minute"
        return f"{minutes} minutes"
    return f"{seconds} seconds"


def log_event(kind, **info):
    entry = {
        "at": current_game_time_seconds(),
        "kind": kind,
        "details": info,
    }
    game_state.setdefault("transcript", []).append(entry)


def emit_chat(name, message, meta=None):
    socketio.emit("chat_update", {"name": name, "message": message})
    details = {"name": name, "message": message}
    if meta:
        details.update(meta)
    log_event("chat", **details)

ai_models = [
    ("Tongyi DeepResearch 30B", "alibaba/Tongyi-DeepResearch-30B-A3B"),
    ("Meituan LongCat Flash", "meituan/LongCat-Flash-Chat"),
    ("NVIDIA Nemotron 9B V2", "nvidia/Nemotron-4-9B-V2"),
    ("Meta Llama 3.3 8B", "meta-llama/llama-3.3-8b-instruct"),
    ("Mistral 7B Instruct", "mistralai/mistral-7b-instruct"),
]

# ---------- helpers ----------
def facilitator(msg):
    emit_chat("Facilitator", msg)


def ai_chat(name, message):
    emit_chat(name, message, meta={"ai": True})

def public_players():
    return [
        {
            "name": p["name"],
            "ready": p.get("ready", False),
            "ai": p.get("ai", False),
            "host": p.get("host", False),
        }
        for p in players
    ]

def build_state_payload():
    payload = {**game_state, "players": public_players(), "required_team_size": current_team_requirement()}
    payload["game_time_seconds"] = current_game_time_seconds()
    payload["phase_timer"] = phase_timer_snapshot()
    payload["transcript_ready"] = game_state.get("status") == "ended"
    payload.pop("transcript", None)
    payload.pop("time_tracker", None)
    payload.pop("extended_discussions", None)
    return payload


def broadcast_state():
    socketio.emit("state", build_state_payload())


def send_state(to_sid):
    socketio.emit("state", build_state_payload(), to=to_sid)

def wait_for_active():
    while game_state["status"] == "paused":
        socketio.sleep(0.2)
    return game_state["status"] != "ended"

def schedule_task(delay, func, *args, **kwargs):
    """Run `func` after `delay` seconds respecting pause/end states."""
    def runner():
        elapsed = 0.0
        step = 0.1
        while elapsed < delay:
            if game_state["status"] == "ended":
                return
            if game_state["status"] == "paused":
                if not wait_for_active():
                    return
                continue
            socketio.sleep(step)
            elapsed += step
        if game_state["status"] == "ended":
            return
        if game_state["status"] == "paused":
            if not wait_for_active():
                return
        func(*args, **kwargs)
    socketio.start_background_task(runner)

def reset_state():
    with state_lock:
        game_state.clear()
        game_state.update(default_game_state())

def current_team_requirement():
    total = len(players)
    sizes = TEAM_SIZES.get(total)
    if not sizes or game_state["mission"] <= 0:
        return 0
    index = min(game_state["mission"] - 1, len(sizes) - 1)
    return sizes[index]

def current_host():
    return next((p for p in players if p.get("host")), None)

def find_player(name):
    return next((p for p in players if p["name"] == name), None)

def find_player_by_sid(sid):
    return next((p for p in players if p.get("sid") == sid), None)


def ensure_ai_memory(player):
    memory = player.setdefault("memory", {
        "trust": {},
        "suspicion": {},
        "history": [],
        "recent_lines": [],
        "vote_log": [],
        "proposal_log": [],
        "speech_log": [],
        "focus": {},
    })
    memory.setdefault("trust", {})
    memory.setdefault("suspicion", {})
    memory.setdefault("history", [])
    memory.setdefault("recent_lines", [])
    memory.setdefault("vote_log", [])
    memory.setdefault("proposal_log", [])
    memory.setdefault("speech_log", [])
    memory.setdefault("focus", {})
    return memory


def join_names(names):
    names = [n for n in names if n]
    if not names:
        return ""
    if len(names) == 1:
        return names[0]
    if len(names) == 2:
        return f"{names[0]} and {names[1]}"
    return ", ".join(names[:-1]) + f", and {names[-1]}"


def ai_persona(player):
    role = player.get("role")
    if role == "Merlin":
        return "merlin"
    if role == "Percival":
        return "percival"
    if role == "Assassin":
        return "assassin"
    if role == "Morgana":
        return "morgana"
    if player.get("alignment") == "Evil":
        return "minion"
    return "servant"


def ai_known_evil(player):
    role = player.get("role")
    if role == "Merlin":
        return list(player.get("known_evil", []))
    if player.get("alignment") == "Evil":
        return [p["name"] for p in players if p.get("alignment") == "Evil" and p["name"] != player["name"]]
    return []


def ai_special_candidates(player):
    if player.get("role") == "Percival":
        return list(player.get("known_glow", []))
    if player.get("role") == "Assassin":
        targets = player.get("suspected_merlin", [])
        if not targets:
            player["suspected_merlin"] = []
        return list(player.get("suspected_merlin", []))
    return []


def ai_candidate_score(leader, candidate_name):
    leader_memory = ensure_ai_memory(leader)
    candidate = find_player(candidate_name)
    base = leader_memory["suspicion"].get(candidate_name, 0.0) - leader_memory["trust"].get(candidate_name, 0.0)

    persona = ai_persona(leader)
    if candidate:
        if persona in ("assassin", "morgana", "minion"):
            if candidate.get("alignment") == "Evil":
                base -= 1.8
            else:
                base += 0.9
        elif persona in ("merlin", "percival", "servant"):
            if candidate_name in ai_known_evil(leader):
                base += 3.0
            elif candidate.get("alignment") == "Good":
                base -= 0.3

    if persona == "percival" and candidate_name in leader.get("known_glow", []):
        base -= 0.4  # lean to protect the glow without certainty

    focus = leader_memory.get("focus", {}).get(candidate_name)
    if focus and focus.get("tag") == "known_evil":
        base += 3.0

    return base + random.uniform(-0.05, 0.05)


def build_ai_team(leader):
    required = current_team_requirement()
    if required <= 0:
        required = max(1, min(len(players), required or len(players)))
    team = [leader["name"]]
    candidates = [p["name"] for p in players if p["name"] != leader["name"]]
    random.shuffle(candidates)
    candidates.sort(key=lambda n: ai_candidate_score(leader, n))
    for candidate in candidates:
        if len(team) >= required:
            break
        team.append(candidate)

    persona = ai_persona(leader)
    if persona in ("assassin", "morgana", "minion"):
        allies = [p["name"] for p in players if p.get("alignment") == "Evil" and p["name"] != leader["name"]]
        ally_on_team = any(find_player(n) and find_player(n).get("alignment") == "Evil" for n in team)
        if not ally_on_team and allies:
            replacement = allies[0]
            if replacement not in team:
                if len(team) >= required:
                    team[-1] = replacement
                else:
                    team.append(replacement)
        # avoid overloading with evil early game to maintain cover
        if game_state.get("mission", 1) <= 2:
            while sum(1 for n in team if find_player(n) and find_player(n).get("alignment") == "Evil") > 1 and len(team) > 1:
                for idx in range(len(team) - 1, 0, -1):
                    member = find_player(team[idx])
                    if member and member.get("alignment") == "Evil" and member["name"] != leader["name"]:
                        replacements = [n for n in candidates if n not in team and (not find_player(n) or find_player(n).get("alignment") != "Evil")]
                        if replacements:
                            team[idx] = replacements[0]
                        break

    return team[:required]


def update_ai_memories(team, result, fails):
    for p in players:
        if not p.get("ai"):
            continue
        memory = ensure_ai_memory(p)
        for member in team:
            if member == p["name"]:
                continue
            if result == "Success":
                memory["trust"][member] = memory["trust"].get(member, 0.0) + 1.0
            else:
                memory["suspicion"][member] = memory["suspicion"].get(member, 0.0) + max(1.0, fails)
        memory["history"].append({
            "mission": game_state.get("mission"),
            "team": list(team),
            "result": result,
            "fails": fails,
        })
        memory["history"] = memory["history"][-6:]

        if result == "Fail" and p.get("alignment") == "Good":
            for member in team:
                if member != p["name"]:
                    memory["suspicion"][member] = memory["suspicion"].get(member, 0.0) + 0.5
        if result == "Success" and p.get("alignment") == "Good":
            for member in team:
                if member != p["name"]:
                    memory["trust"][member] = memory["trust"].get(member, 0.0) + 0.3


def record_vote_outcome(votes, approved):
    mission = game_state.get("mission")
    team = list(game_state.get("proposed_team") or [])
    leader = players[game_state["leader_index"]]["name"] if players else None

    team_suspicion = {}
    for p in players:
        if not p.get("ai"):
            continue
        mem = ensure_ai_memory(p)
        # log vote event
        mem["vote_log"].append({
            "mission": mission,
            "leader": leader,
            "team": list(team),
            "votes": dict(votes),
            "approved": approved,
        })
        mem["vote_log"] = mem["vote_log"][-8:]

        perceived_risk = sum(mem["suspicion"].get(member, 0.0) - mem["trust"].get(member, 0.0) for member in team if member != p["name"])
        team_suspicion[p["name"]] = perceived_risk

    for voter, ballot in votes.items():
        for observer in players:
            if not observer.get("ai") or observer["name"] == voter:
                continue
            mem = ensure_ai_memory(observer)
            persona = ai_persona(observer)
            perceived_risk = team_suspicion.get(observer["name"], 0.0)
            delta = 0.2

            if persona in ("merlin", "servant", "percival"):
                if ballot == "Approve" and perceived_risk > 0.8:
                    mem["suspicion"][voter] = mem["suspicion"].get(voter, 0.0) + delta + perceived_risk * 0.1
                if ballot == "Reject" and perceived_risk < -0.3:
                    mem["trust"][voter] = mem["trust"].get(voter, 0.0) + delta
            else:
                # Evil reading the table to find Merlin/Good leaders
                if ballot == "Reject" and perceived_risk < -0.3:
                    mem["suspicion"][voter] = mem["suspicion"].get(voter, 0.0) + 0.15
                if ballot == "Approve" and perceived_risk > 0.5:
                    mem["trust"][voter] = mem["trust"].get(voter, 0.0) + 0.1

            if persona == "assassin":
                # track potential Merlin candidates based on insightful votes
                suspects = observer.setdefault("suspected_merlin", [])
                if ballot == "Reject" and perceived_risk < -0.5:
                    if voter not in suspects:
                        suspects.append(voter)
                elif ballot == "Approve" and perceived_risk > 1.0 and voter in suspects:
                    suspects.remove(voter)
                observer["suspected_merlin"] = suspects[:5]


def generate_ai_message(player, stage, leader=None, team=None, context=None):
    memory = ensure_ai_memory(player)
    name = player["name"]
    context = context or []
    human_names = [p["name"] for p in players if not p.get("ai")]
    persona = ai_persona(player)
    stage_key = mission_stage()
    stage_cfg = stage_config(stage_key)

    neutral_options = stage_lines(stage_cfg, "neutral", persona) or DEFAULT_NEUTRAL_PROMPTS
    analysis_options = stage_lines(stage_cfg, "analysis_prompts", persona) or DEFAULT_ANALYSIS_LINES
    suspicion_options = stage_lines(stage_cfg, "suspicion_lines", persona) or DEFAULT_SUSPICION_LINES
    trust_options = stage_lines(stage_cfg, "trust_lines", persona) or DEFAULT_TRUST_LINES
    callout_options = stage_lines(stage_cfg, "callouts", persona) or DEFAULT_CALLOUT_LINES

    suspicion_threshold = stage_threshold(stage_cfg, "suspicion", persona, 1.3)
    trust_threshold = stage_threshold(stage_cfg, "trust", persona, 1.0)
    vote_suspicion_threshold = max(0.5, suspicion_threshold - 0.2)
    vote_trust_threshold = trust_threshold - 0.1

    recent_messages = [c.get("message") for c in context if c.get("message")]
    personal_recent = memory.get("recent_lines", [])

    def last_other_speaker():
        for entry in reversed(context):
            speaker = entry.get("name")
            if speaker and speaker != name and find_player(speaker):
                return entry
        return None

    last_entry = last_other_speaker()

    suspicion_pairs = sorted(
        ((n, score) for n, score in memory["suspicion"].items() if find_player(n)),
        key=lambda kv: kv[1],
        reverse=True,
    )
    trust_pairs = sorted(
        ((n, score) for n, score in memory["trust"].items() if find_player(n)),
        key=lambda kv: kv[1],
        reverse=True,
    )

    def top_name(pairs, exclude=None):
        exclude = set(exclude or [])
        for n, score in pairs:
            if n not in exclude:
                return n, score
        return None, None

    base_call_prob_map = {
        "icebreaker": 0.35,
        "early_logic": 0.45,
        "mid_turn": 0.5,
        "high_tension": 0.55,
        "finale": 0.6,
    }
    stage_call_prob = base_call_prob_map.get(stage_key, 0.45)
    if persona in ("merlin", "percival"):
        stage_call_prob += 0.05
    elif persona in ("assassin", "morgana", "minion"):
        if stage_key in ("icebreaker", "early_logic"):
            stage_call_prob -= 0.05
        elif stage_key in ("high_tension", "finale"):
            stage_call_prob += 0.05
    stage_call_prob = max(0.15, min(0.7, stage_call_prob))

    def ping_human(probability=None):
        prob = probability if probability is not None else stage_call_prob
        choices = [n for n in human_names if find_player(n)]
        if choices and random.random() < prob:
            return random.choice(choices)
        return None

    def neutral_prompt():
        line = pick_line(neutral_options)
        return line or random.choice(DEFAULT_NEUTRAL_PROMPTS)

    def analysis_prompt():
        line = pick_line(analysis_options)
        return line or random.choice(DEFAULT_ANALYSIS_LINES)

    def suspicion_line(target):
        line = pick_line(suspicion_options, target=target)
        if not line:
            line = pick_line(DEFAULT_SUSPICION_LINES, target=target)
        return line

    def trust_line(target):
        line = pick_line(trust_options, target=target)
        if not line:
            line = pick_line(DEFAULT_TRUST_LINES, target=target)
        return line

    def push_for_input(target=None):
        target_name = target or "someone"
        line = pick_line(callout_options, target=target_name)
        if not line:
            line = pick_line(DEFAULT_CALLOUT_LINES, target=target_name)
        return line

    def mission_memory_line():
        if not memory["history"]:
            return None
        last = memory["history"][-1]
        if not last:
            return None
        team_line = join_names(last.get("team", [])[:3]) or "that crew"
        mission_num = last.get("mission") or "?"
        if last.get("result") == "Fail":
            phrases = [
                f"Mission {mission_num} flopped with {team_line}; that still matters to me.",
                f"We're still cleaning up the fail from mission {mission_num} and {team_line} is why I'm edgy.",
            ]
        else:
            phrases = [
                f"Mission {mission_num} worked with {team_line}, so I'm inclined to trust that energy again.",
                f"That success on mission {mission_num} with {team_line} buys a bit of goodwill from me.",
            ]
        return random.choice(phrases)

    def build_message():
        sentences = []
        suspect_name, suspect_score = top_name(suspicion_pairs)
        trusted_name, trusted_score = top_name(trust_pairs)
        target_from_last = last_entry.get("name") if last_entry else None
        if target_from_last and not find_player(target_from_last):
            target_from_last = None

        if stage == "proposal_discussion":
            proposed_allies = [n for n in build_ai_team(player) if n != name]

            if name == leader:
                if proposed_allies:
                    picks = join_names(proposed_allies[:3])
                    leader_lines = [
                        f"Right now I'm eyeing {picks} for this mission.",
                        f"I'm leaning toward {picks}; poke holes if you see them.",
                        f"{picks} feels like the cleanest trio if no one objects fast.",
                    ]
                    sentences.append(random.choice(leader_lines))
                elif suspect_name and suspect_score >= 1.2:
                    sentences.append(random.choice([
                        f"I'm not comfortable dragging {suspect_name} along yet.",
                        f"{suspect_name} still makes me twitchy after that last round.",
                    ]))
                else:
                    sentences.append(neutral_prompt())
                    if stage_key != "icebreaker":
                        analysis_line = analysis_prompt()
                        if analysis_line:
                            sentences.append(analysis_line)

                caller = target_from_last or ping_human(0.65)
                call_line = push_for_input(caller)
                if call_line:
                    sentences.append(call_line)
            else:
                if suspect_name and suspect_score >= suspicion_threshold:
                    line = suspicion_line(suspect_name)
                    if line:
                        sentences.append(line)
                    caller = target_from_last or ping_human()
                    call_line = push_for_input(caller)
                    if call_line:
                        sentences.append(call_line)
                elif trusted_name and trusted_score >= trust_threshold:
                    line = trust_line(trusted_name)
                    if line:
                        sentences.append(line)
                    caller = target_from_last or ping_human(0.35)
                    call_line = push_for_input(caller)
                    if call_line:
                        sentences.append(call_line)
                    else:
                        mem_line = mission_memory_line()
                        if mem_line:
                            sentences.append(mem_line)
                else:
                    sentences.append(neutral_prompt())
                    if stage_key != "icebreaker":
                        analysis_line = analysis_prompt()
                        if analysis_line:
                            sentences.append(analysis_line)
                    caller = target_from_last or ping_human()
                    call_line = push_for_input(caller)
                    if call_line:
                        sentences.append(call_line)

        elif stage == "vote_discussion":
            team_members = team or list(game_state.get("proposed_team") or [])
            suspects_on_team = [n for n in team_members if memory["suspicion"].get(n, 0.0) >= vote_suspicion_threshold]
            trusted_on_team = [n for n in team_members if memory["trust"].get(n, 0.0) >= vote_trust_threshold]

            if suspects_on_team:
                focus = suspects_on_team[0]
                line = suspicion_line(focus)
                if line:
                    sentences.append(line)
                caller = target_from_last or ping_human()
                call_line = push_for_input(caller)
                if call_line:
                    sentences.append(call_line)
            elif trusted_on_team:
                anchor = trusted_on_team[0]
                line = trust_line(anchor)
                if line:
                    sentences.append(line)
                mem_line = mission_memory_line()
                if mem_line:
                    sentences.append(mem_line)
            else:
                sentences.append(neutral_prompt())
                analysis_line = analysis_prompt()
                if analysis_line:
                    sentences.append(analysis_line)
                caller = target_from_last or ping_human()
                call_line = push_for_input(caller)
                if call_line:
                    sentences.append(call_line)

        if not sentences:
            analysis_line = analysis_prompt()
            if analysis_line:
                sentences.append(analysis_line)
            else:
                fallback = [
                    "I'm processing all of this; someone tug me one way or another.",
                    "Still chewing on the info-nudge me if you've got a gut call.",
                    "I'm not convinced yet; throw me a sharper read.",
                ]
                sentences.append(random.choice(fallback))

        sentences = [s for s in sentences if s]
        if not sentences:
            return None
        return " ".join(sentences)

    attempts = 0
    message = None
    while attempts < 5:
        attempts += 1
        candidate = build_message()
        if not candidate:
            continue
        if candidate not in personal_recent[-4:] and candidate not in recent_messages[-6:]:
            message = candidate
            break
        message = candidate

    if not message:
        return None

    tags = [
        "Still open-minded if someone can sway me.",
        "Happy to pivot if you have receipts.",
        "If you've got a counter, drop it fast.",
    ]
    if message in personal_recent[-4:] or message in recent_messages[-6:]:
        message = f"{message} {random.choice(tags)}"

    personal_recent.append(message)
    memory["recent_lines"] = personal_recent[-8:]
    memory.setdefault("speech_log", []).append({
        "mission": game_state.get("mission"),
        "stage": stage,
        "message": message,
    })
    memory["speech_log"] = memory["speech_log"][-12:]

    return message


def queue_ai_discussion(stage, leader=None, team=None):
    ai_players = [p for p in players if p.get("ai")]
    if not ai_players:
        return

    transcript = game_state.get("transcript") or []
    recent_context = [
        {
            "name": entry.get("details", {}).get("name"),
            "message": entry.get("details", {}).get("message"),
        }
        for entry in transcript
        if entry.get("kind") == "chat"
    ][-6:]
    context = [c for c in recent_context if c.get("name") and find_player(c.get("name"))]

    stage_key = mission_stage()
    stage_cfg = stage_config(stage_key)

    if stage == "proposal_discussion":
        msg_range = stage_discussion_range(stage_cfg, "proposal", "discussion_messages", (6, 7))
        total_messages = random.randint(msg_range[0], msg_range[1])
        delay_range = stage_discussion_range(stage_cfg, "proposal", "start_delay", (2.5, 4.0))
        base_delay = random.uniform(*delay_range)
        interval_range = stage_discussion_range(stage_cfg, "proposal", "discussion_interval", (5.5, 9.0))
    else:
        msg_range = stage_discussion_range(stage_cfg, "vote", "discussion_messages", (4, 6))
        total_messages = random.randint(msg_range[0], msg_range[1])
        delay_range = stage_discussion_range(stage_cfg, "vote", "start_delay", (2.0, 3.5))
        base_delay = random.uniform(*delay_range)
        interval_range = stage_discussion_range(stage_cfg, "vote", "discussion_interval", (4.0, 7.0))

    leader_ai_name = None
    if leader:
        leader_player = find_player(leader)
        if leader_player and leader_player.get("ai"):
            leader_ai_name = leader_player["name"]

    def emit_next_message(remaining, last_speaker, preferred=None):
        if remaining <= 0:
            return
        if game_state.get("status") != "running":
            return
        if game_state.get("phase") != stage:
            return

        preferred_player = None
        if preferred:
            preferred_player = next((p for p in ai_players if p["name"] == preferred), None)

        candidates = [p for p in ai_players if p["name"] != last_speaker]
        if not candidates:
            candidates = ai_players[:]

        if preferred_player and preferred_player in candidates:
            others = [p for p in candidates if p != preferred_player]
            random.shuffle(others)
            candidate_order = [preferred_player] + others
        else:
            candidate_order = candidates[:]
            random.shuffle(candidate_order)

        speaker = None
        message = None
        for candidate in candidate_order:
            attempt = generate_ai_message(candidate, stage, leader=leader, team=team, context=context)
            if attempt:
                speaker = candidate
                message = attempt
                break

        if not speaker or not message:
            return

        ai_chat(speaker["name"], message)
        context.append({"name": speaker["name"], "message": message})

        remaining -= 1
        if remaining <= 0:
            return

        next_delay = random.uniform(*interval_range)
        schedule_task(next_delay, emit_next_message, remaining, speaker["name"], None)

    schedule_task(base_delay, emit_next_message, total_messages, None, leader_ai_name)


def begin_proposal_phase(expected_leader):
    if game_state.get("status") != "running" or game_state.get("phase") != "proposal_discussion":
        return
    if not players:
        return
    leader = players[game_state["leader_index"]]["name"]
    if leader != expected_leader:
        return
    clear_phase_timer()
    game_state["phase"] = "proposal"
    facilitator("🕒 Discussion is over. Leader, please submit your team proposal.")
    broadcast_state()
    socketio.emit("prompt_proposal", {
        "leader": leader,
        "players": [p["name"] for p in players]
    })
    leader_player = find_player(leader)
    if leader_player and leader_player.get("ai"):
        schedule_task(2, ai_auto_propose, leader)


def process_team_proposal(team, leader):
    if game_state["status"] != "running" or game_state["phase"] != "proposal":
        return
    game_state["proposed_team"] = team
    facilitator(f"{leader} has proposed the team: {', '.join(team)}.")
    duration = discussion_duration("vote_discussion")
    facilitator(f"🗳️ Take {duration_text(duration)} to discuss before voting begins.")
    game_state["phase"] = "vote_discussion"
    game_state["votes"] = {}
    game_state["vote_order"] = [p["name"] for p in players]
    game_state["current_voter"] = None
    stage_key = mission_stage()
    proposal_snapshot = {
        "mission": game_state.get("mission"),
        "leader": leader,
        "team": list(team),
        "stage": stage_key,
    }
    for participant in players:
        if participant.get("ai"):
            mem = ensure_ai_memory(participant)
            mem.setdefault("proposal_log", []).append(proposal_snapshot.copy())
            mem["proposal_log"] = mem["proposal_log"][-8:]
    start_phase_timer(duration, "vote_discussion")
    queue_ai_discussion("vote_discussion", leader=leader, team=team)
    broadcast_state()
    schedule_task(duration, begin_voting_phase)


def begin_voting_phase():
    if game_state["status"] != "running" or game_state.get("phase") != "vote_discussion":
        return
    clear_phase_timer()
    game_state["phase"] = "voting"
    game_state["current_voter"] = None
    facilitator("🗳️ Voting phase has begun!")
    broadcast_state()
    schedule_task(0, advance_voting)

def conclude_game(winner):
    if game_state["status"] == "ended":
        return
    stop_game_clock()
    clear_phase_timer()
    game_state["status"] = "ended"
    game_state["phase"] = "finished"
    game_state["winner"] = winner
    reveal_roles_summary(winner)
    broadcast_state()

def mission_fail_threshold():
    if len(players) >= 7 and game_state["mission"] == 4:
        return 2
    return 1

def trigger_assassin_phase():
    assassin = next((p for p in players if p.get("role") == "Assassin"), None)
    if not assassin:
        conclude_game("Good")
        return
    clear_phase_timer()
    game_state["phase"] = "assassin"
    game_state["assassin_guessed"] = False
    facilitator("🗡️ Assassin, identify Merlin to steal victory for the Evil team!")
    targets = [p["name"] for p in players if p["name"] != assassin["name"]]
    if assassin["ai"]:
        schedule_task(2, ai_assassin_guess, assassin["name"], targets)
    else:
        socketio.emit("prompt_assassin", {"targets": targets}, to=assassin["sid"])
    broadcast_state()

def ai_assassin_guess(assassin_name, targets):
    if not targets:
        conclude_game("Good")
        return
    guess = random.choice(targets)
    resolve_assassin_guess(assassin_name, guess)

def resolve_assassin_guess(assassin_name, guess):
    if game_state["status"] == "ended":
        return
    merlin = next((p for p in players if p.get("role") == "Merlin"), None)
    game_state["assassin_target"] = guess
    game_state["assassin_guessed"] = True
    if merlin and merlin["name"] == guess:
        facilitator(f"😱 Assassin eliminated Merlin ({guess})! Evil claims victory.")
        conclude_game("Evil")
    else:
        facilitator(f"🛡️ Assassin guessed {guess} - Merlin survives! Good prevails.")
        conclude_game("Good")

def reveal_roles_summary(winner):
    facilitator(f"🏁 Game over! Winner: {winner}. Congratulations!")
    lines = []
    for p in players:
        lines.append(f"{p['name']} → {p.get('role')} ({p.get('alignment')})")
    facilitator("🤫 Role reveal:")
    for line in lines:
        facilitator(line)
    if game_state.get("assassin_target"):
        facilitator(f"🗡️ Assassin target was: {game_state['assassin_target']}.")

def assign_roles():
    roles = ["Merlin", "Assassin", "Percival", "Morgana", "Servant"]
    random.shuffle(roles)
    for i, p in enumerate(players):
        p["role"] = roles[i]
        p["alignment"] = ROLE_ALIGNMENT.get(p["role"], "Good")
        if p.get("ai"):
            p["memory"] = {
                "trust": {},
                "suspicion": {},
                "history": [],
                "recent_lines": [],
                "vote_log": [],
                "proposal_log": [],
                "speech_log": [],
                "focus": {},
            }
        else:
            p.pop("memory", None)
    share_role_information()
    facilitator("🎭 Roles assigned privately.")
    for p in players:
        if p["ai"]:
            continue
        info = role_information_message(p)
        socketio.emit("private_role", {"msg": info}, to=p["sid"])

def share_role_information():
    evil_names = [p["name"] for p in players if p.get("alignment") == "Evil"]
    assassin = next((p for p in players if p.get("role") == "Assassin"), None)
    morgana = next((p for p in players if p.get("role") == "Morgana"), None)
    percival = next((p for p in players if p.get("role") == "Percival"), None)
    merlin = next((p for p in players if p.get("role") == "Merlin"), None)

    if merlin:
        known_evil = [n for n in evil_names if n != merlin["name"]]
        merlin["known_evil"] = known_evil
        if merlin.get("ai"):
            mem = ensure_ai_memory(merlin)
            for n in known_evil:
                mem["suspicion"][n] = mem["suspicion"].get(n, 0.0) + 2.0
                mem["focus"][n] = {"tag": "known_evil"}

    if assassin and assassin["ai"]:
        assassin["known_players"] = [morgana["name"]] if morgana else []
        assassin.setdefault("suspected_merlin", [])
    if morgana and morgana["ai"]:
        morgana["known_players"] = [assassin["name"]] if assassin else []
    if percival and percival["ai"]:
        glow = [n for n in [morgana["name"] if morgana else None, next((p["name"] for p in players if p.get("role") == "Merlin"), None)] if n]
        random.shuffle(glow)
        percival["known_players"] = glow
        percival["known_glow"] = glow

def role_information_message(player):
    role = player.get("role")
    base = f"Your role is **{role}**."
    if role == "Merlin":
        evils = [p["name"] for p in players if p.get("alignment") == "Evil" and p["name"] != player["name"]]
        return base + (f" You observe the following evil players: {', '.join(evils)}." if evils else " No evil players detected.")
    if role == "Percival":
        candidates = [p["name"] for p in players if p.get("role") in ("Merlin", "Morgana")]
        random.shuffle(candidates)
        return base + (f" You see magical auras around: {', '.join(candidates)} (one is Merlin, one is Morgana)." if candidates else " You sense no guides.")
    if role == "Morgana":
        assassin = next((p["name"] for p in players if p.get("role") == "Assassin"), None)
        return base + (f" You coordinate with Assassin: {assassin}." if assassin else " No Assassin detected.")
    if role == "Assassin":
        morgana = next((p["name"] for p in players if p.get("role") == "Morgana"), None)
        return base + (f" You know Morgana is: {morgana}." if morgana else " No Morgana detected.")
    return base + " Trust your instincts."

def ai_auto_propose(leader_name):
    if game_state["status"] != "running" or game_state["phase"] != "proposal":
        return
    leader = find_player(leader_name)
    if not leader or not leader.get("ai"):
        return
    team = build_ai_team(leader)
    if team:
        readable = ", ".join(team)
        rationale = ""
        if len(team) > 1:
            anchor = team[1]
            rationale = f"I trust how {anchor} handled the lobby." if leader.get("alignment") == "Good" else f"{anchor} keeps pressure off us."
        ai_chat(leader_name, f"Locking in {readable}. {rationale}".strip())

    def submit(selected_team=list(team)):
        process_team_proposal(selected_team, leader_name)

    schedule_task(1, submit)

# ---------- routes ----------
@app.route("/")
def index():
    return render_template("index.html")

# ---------- socket events ----------
@socketio.on("connect")
def connected():
    emit("connected", {"sid": request.sid})
    send_state(request.sid)

@socketio.on("join_game")
def join_game(data):
    name, sid = data["name"], data["sid"]
    if any(p["name"] == name for p in players):
        emit("chat_update", {"name": "Facilitator", "message": f"{name} already joined."})
        return
    first = len(players) == 0
    p = {"name": name, "sid": sid, "ready": False, "ai": False, "host": first}
    players.append(p)
    facilitator(f"{name} joined the lobby.")
    if first:
        facilitator(f"👑 {name} is the host.")
    broadcast_state()

@socketio.on("toggle_ready")
def toggle_ready(data):
    if game_state["phase"] != "lobby":
        emit("chat_update", {"name": "Facilitator", "message": "Ready status can only be changed in the lobby."}, to=request.sid)
        return
    n = data["name"]
    for p in players:
        if p["name"] == n:
            p["ready"] = not p["ready"]
            facilitator(f"{n} is now {'✅ Ready' if p['ready'] else '❌ Not Ready'}.")
            break
    if all(p["ready"] for p in players if not p["ai"]):
        facilitator("All humans ready. Waiting for host …")
    broadcast_state()

@socketio.on("start_game")
def start_game(data):
    host = current_host()
    if not host or host["name"] != data["host"]:
        facilitator("Only the host can start.")
        return
    if game_state["status"] == "running":
        facilitator("Game is already running.")
        return
    if not all(p.get("ready") for p in players if not p["ai"]):
        facilitator("All human players must be ready before starting.")
        return
    reset_state()

    for p in players:
        p.pop("memory", None)

    while len(players) < 5:
        mname, _ = ai_models[len(players) % len(ai_models)]
        players.append({"name": mname, "ready": True, "ai": True, "sid": None, "host": False})

    for p in players:
        p["ready"] = p["ai"]

    game_state.update({
        "phase": "proposal_discussion",
        "status": "running",
        "mission": 1,
        "leader_index": 0,
        "successes": 0,
        "fails": 0,
        "votes": {},
        "proposed_team": [],
        "history": [],
        "vote_order": [],
        "current_voter": None,
        "mission_actions": {},
        "rejections_in_row": 0,
        "winner": None,
        "assassin_target": None,
        "assassin_guessed": False,
    })
    assign_roles()
    start_game_clock()
    clear_phase_timer()
    facilitator("🎬 The game begins!")
    next_phase()


@socketio.on("start_ai_simulation")
def start_ai_simulation():
    if game_state["status"] == "running":
        facilitator("Game is already running.")
        return
    if any(not p.get("ai") for p in players):
        facilitator("Cannot auto-start while human players are present.")
        return

    players.clear()
    reset_state()

    for idx in range(5):
        mname, _ = ai_models[idx % len(ai_models)]
        players.append({
            "name": mname,
            "ready": True,
            "ai": True,
            "sid": None,
            "host": idx == 0,
        })

    for idx, p in enumerate(players):
        facilitator(f"{p['name']} joined the lobby.")
        if idx == 0:
            facilitator(f"👑 {p['name']} is the host.")

    broadcast_state()

    game_state.update({
        "phase": "proposal_discussion",
        "status": "running",
        "mission": 1,
        "leader_index": 0,
        "successes": 0,
        "fails": 0,
        "votes": {},
        "proposed_team": [],
        "history": [],
        "vote_order": [],
        "current_voter": None,
        "mission_actions": {},
        "rejections_in_row": 0,
        "winner": None,
        "assassin_target": None,
        "assassin_guessed": False,
    })
    assign_roles()
    start_game_clock()
    clear_phase_timer()
    facilitator("🎬 The game begins!")
    next_phase()

@socketio.on("chat_message")
def chat_message(data):
    emit_chat(data["name"], data["message"])

@socketio.on("pause_game")
def pause_game(data):
    host = current_host()
    if not host or host["name"] != data.get("host"):
        facilitator("Only the host can pause the game.")
        return
    if game_state["status"] != "running":
        return
    game_state["status"] = "paused"
    pause_game_clock()
    pause_phase_timer()
    facilitator("⏸️ Game paused.")
    broadcast_state()

@socketio.on("resume_game")
def resume_game(data):
    host = current_host()
    if not host or host["name"] != data.get("host"):
        facilitator("Only the host can resume the game.")
        return
    if game_state["status"] != "paused":
        return
    game_state["status"] = "running"
    resume_game_clock()
    resume_phase_timer()
    facilitator("▶️ Game resumed.")
    broadcast_state()
    if game_state.get("phase") == "voting":
        schedule_task(0, advance_voting)

@socketio.on("end_game")
def end_game_event(data):
    host = current_host()
    if not host or host["name"] != data.get("host"):
        facilitator("Only the host can end the game.")
        return
    conclude_game(winner="Manual end")

@socketio.on("start_new_game")
def start_new_game(data):
    host = current_host()
    if not host or host["name"] != data.get("host"):
        facilitator("Only the host can start a new game.")
        return
    players[:] = [p for p in players if not p.get("ai")]
    for p in players:
        p["ready"] = False
        p.pop("role", None)
        p.pop("alignment", None)
        p.pop("memory", None)
    reset_state()
    facilitator("🔄 Lobby reset. Players, please ready up.")
    broadcast_state()


@socketio.on("request_replay")
def request_replay(data):
    available = game_state.get("status") == "ended"
    payload = {"available": available}
    if available:
        payload.update({
            "transcript": list(game_state.get("transcript") or []),
            "history": list(game_state.get("history") or []),
            "players": [
                {
                    "name": p["name"],
                    "role": p.get("role"),
                    "alignment": p.get("alignment"),
                    "ai": p.get("ai", False),
                }
                for p in players
            ],
            "winner": game_state.get("winner"),
        })
    emit("replay_data", payload, to=request.sid)

@socketio.on("assassin_guess")
def assassin_guess(data):
    assassin = next((p for p in players if p.get("role") == "Assassin"), None)
    if (
        not assassin
        or assassin["name"] != data.get("assassin")
        or assassin.get("sid") != request.sid
    ):
        return
    if game_state["phase"] != "assassin" or game_state.get("assassin_guessed"):
        return
    target = data.get("target")
    if not target:
        return
    resolve_assassin_guess(assassin["name"], target)
@socketio.on("proposal_submit")
def proposal_submit(data):
    if game_state["status"] != "running" or game_state["phase"] != "proposal":
        return
    proposer = find_player_by_sid(request.sid)
    leader = players[game_state["leader_index"]]["name"]
    if not proposer or proposer["name"] != leader:
        facilitator("Only the current leader may submit a proposal.")
        return
    team = data["team"]
    required = current_team_requirement()
    if required and len(team) != required:
        facilitator(f"Proposal must include exactly {required} players.")
        if proposer and proposer.get("sid"):
            socketio.emit("proposal_error", {"message": f"Select exactly {required} players."}, to=proposer["sid"])
        return
    for member in team:
        if not find_player(member):
            facilitator(f"{member} is not a valid player.")
            if proposer and proposer.get("sid"):
                socketio.emit("proposal_error", {"message": f"{member} is not a valid player."}, to=proposer["sid"])
            return
    process_team_proposal(team, leader)

def advance_voting():
    """Prompt the next voter in order or finalize when everyone has voted."""
    if game_state["status"] != "running" or game_state["phase"] != "voting":
        return
    with vote_lock:
        pending = [n for n in game_state.get("vote_order", []) if n not in game_state["votes"]]
        if not pending:
            game_state["current_voter"] = None
            finalize_votes()
            return

        next_name = pending[0]
        if game_state.get("current_voter") == next_name:
            return  # Already waiting on this voter.

        player = find_player(next_name)
        if not player:
            # Player disconnected; skip them.
            game_state["vote_order"] = [n for n in game_state["vote_order"] if n != next_name]
            game_state["current_voter"] = None
            schedule_task(0, advance_voting)
            return

        game_state["current_voter"] = next_name

    if player["ai"]:
        schedule_task(1, ai_cast_vote, next_name)
    else:
        socketio.emit("prompt_vote", {"player": next_name}, to=player["sid"])

def ai_cast_vote(name):
    player = find_player(name)
    if not player:
        return
    team = list(game_state.get("proposed_team", []))
    memory = ensure_ai_memory(player)

    persona = ai_persona(player)
    stage_key = mission_stage()
    stage_cfg = stage_config(stage_key)

    def team_risk(observer):
        risk = 0.0
        for member in team:
            if member == observer["name"]:
                continue
            risk += ai_candidate_score(observer, member)
        return risk

    risk_score = team_risk(player)

    vote = None
    if persona in ("assassin", "morgana", "minion"):
        policy = stage_vote_policy(stage_cfg, persona)
        reject_threshold = policy.get("reject_if_risk_over")
        approve_threshold = policy.get("approve_if_risk_under")
        if reject_threshold is not None and risk_score > reject_threshold:
            vote = "Reject"
        elif approve_threshold is not None and risk_score < approve_threshold:
            vote = "Approve"
        if vote is None:
            approve_bias = policy.get("approve_bias")
            if approve_bias is not None:
                vote = "Approve" if random.random() < approve_bias else "Reject"
        if vote is None:
            vote = "Reject" if random.random() < 0.5 else "Approve"
    else:
        risk_threshold = stage_threshold(stage_cfg, "risk", persona, 0.6)
        approval_threshold = stage_threshold(stage_cfg, "approval", persona, -0.4)
        if risk_score > risk_threshold:
            vote = "Reject"
        elif risk_score < approval_threshold:
            vote = "Approve"
        else:
            bias_bucket = stage_cfg.get("vote_bias", {})
            bias = bias_bucket.get(persona, bias_bucket.get("default", 0.5))
            vote = "Approve" if random.random() < bias else "Reject"

    vote_reasons_cfg = stage_cfg.get("vote_reasons", {})

    def pick_vote_reason(outcome, **kwargs):
        bucket = vote_reasons_cfg.get(outcome.lower(), {})
        lines = list(bucket.get("default", []))
        lines.extend(bucket.get(persona, []))
        line = pick_line(lines, **kwargs)
        if line:
            return line
        if outcome.lower() == "approve":
            fallbacks = [
                "Looks solid enough; approving keeps momentum on our side.",
                "Approve from me-I'd rather learn by running it.",
            ]
        else:
            fallbacks = [
                "Rejecting; this mix still worries me.",
                "I can't approve while the risk feels this high.",
            ]
        return random.choice(fallbacks)

    reason_chance_bucket = stage_cfg.get("vote_reason_chance", {})
    reason_chance = reason_chance_bucket.get(persona, reason_chance_bucket.get("default", 0.75))

    if random.random() < reason_chance and team:
        anchor = min(team, key=lambda member: ai_candidate_score(player, member)) if team else None
        suspect = max(team, key=lambda member: ai_candidate_score(player, member)) if team else None
        if vote == "Approve":
            message = pick_vote_reason("approve", anchor=anchor or "someone", team=", ".join(team))
        else:
            message = pick_vote_reason("reject", suspect=suspect or "someone", team=", ".join(team))
        if message:
            schedule_task(0.3, ai_chat, name, message)

    with vote_lock:
        game_state["votes"][name] = vote
        game_state["current_voter"] = None
    facilitator(f"{name} voted ({vote}).")
    advance_voting()

@socketio.on("vote_submit")
def vote_submit(data):
    """Triggered when human player submits a vote."""
    voter = data["name"]
    vote = data["vote"]
    if game_state["phase"] != "voting" or game_state["status"] == "ended":
        return
    player = find_player_by_sid(request.sid)
    if not player or player["name"] != voter:
        return
    if voter in game_state["votes"]:
        return
    with vote_lock:
        game_state["votes"][voter] = vote
        game_state["current_voter"] = None
    facilitator(f"{voter} voted ({vote}).")

    advance_voting()

def finalize_votes():
    if game_state["phase"] != "voting":
        return
    approves = list(game_state["votes"].values()).count("Approve")
    facilitator(f"🗳️ Voting results → {approves}/{len(players)} approved.")
    game_state["vote_order"] = []
    game_state["current_voter"] = None
    record_vote_outcome(dict(game_state["votes"]), approves > len(players) / 2)
    if approves > len(players) / 2:
        facilitator("✅ Team approved! Mission begins soon …")
        game_state["phase"] = "mission"
        game_state["rejections_in_row"] = 0
        broadcast_state()
        schedule_task(2, mission_phase)
    else:
        facilitator("❌ Team rejected. Next leader will propose.")
        game_state["leader_index"] = (game_state["leader_index"] + 1) % len(players)
        game_state["phase"] = "proposal"
        game_state["rejections_in_row"] += 1
        if game_state["rejections_in_row"] >= game_state["max_rejections"]:
            facilitator("❌ Five consecutive rejections! Evil team wins by stalemate.")
            conclude_game("Evil")
            return
        broadcast_state()
        schedule_task(2, next_phase)

def mission_phase():
    if game_state["status"] != "running" or game_state["phase"] != "mission":
        return
    clear_phase_timer()
    facilitator("🚀 Mission underway! Selected players are preparing to act.")
    if mission_fail_threshold() > 1:
        facilitator("⚠️ This mission requires two fails to sabotage.")
    team = game_state["proposed_team"]
    game_state["mission_actions"] = {}
    for n in team:
        p = find_player(n)
        if not p:
            continue
        if p["ai"]:
            if p.get("alignment") == "Evil":
                sabotage_chance = evil_sabotage_probability(p)
                act = "Fail" if random.random() < sabotage_chance else "Success"
            else:
                act = "Success"
            game_state["mission_actions"][n] = act
            facilitator(f"{n} acted.")
        else:
            socketio.emit("prompt_mission", {"player": n}, to=p["sid"])
    if len(game_state["mission_actions"]) == len(team):
        schedule_task(0.1, check_mission_result)

@socketio.on("mission_action")
def mission_action(data):
    if game_state["phase"] != "mission" or game_state["status"] == "ended":
        return
    player = find_player_by_sid(request.sid)
    if not player or player["name"] != data["name"]:
        return
    if player["name"] not in game_state["proposed_team"]:
        return
    if player["name"] in game_state["mission_actions"]:
        return
    game_state["mission_actions"][data["name"]] = data["action"]
    facilitator(f"{data['name']} acted.")
    if len(game_state["mission_actions"]) == len(game_state["proposed_team"]):
        check_mission_result()

def check_mission_result():
    if game_state["phase"] != "mission" or game_state["status"] == "ended":
        return
    fails = list(game_state["mission_actions"].values()).count("Fail")
    threshold = mission_fail_threshold()
    result = "Success" if fails < threshold else "Fail"
    if result == "Success":
        game_state["successes"] += 1
        facilitator("🎉 Mission succeeded!")
    else:
        game_state["fails"] += 1
        facilitator("💀 Mission failed!")
    team_snapshot = list(game_state["proposed_team"])
    update_ai_memories(team_snapshot, result, fails)
    game_state["history"].append(
        {
            "mission": game_state["mission"],
            "result": result,
            "team": team_snapshot,
            "fails": fails,
        }
    )
    game_state["mission_actions"] = {}
    game_state["votes"] = {}

    if game_state["successes"] >= 3:
        facilitator("🏆 Three successful missions!")
        trigger_assassin_phase()
    elif game_state["fails"] >= 3:
        facilitator("😈 Three missions failed! Evil wins immediately.")
        conclude_game("Evil")
    else:
        game_state["mission"] += 1
        game_state["leader_index"] = (game_state["leader_index"] + 1) % len(players)
        game_state["phase"] = "proposal"
        game_state["proposed_team"] = []
        schedule_task(3, next_phase)
    broadcast_state()

def next_phase():
    if game_state["status"] == "ended":
        return
    if not players:
        return
    leader = players[game_state["leader_index"]]["name"]
    facilitator(f"🔸 Mission {game_state['mission']} | Leader: {leader}")
    duration = discussion_duration("proposal_discussion")
    facilitator(f"🗣️ Discuss for {duration_text(duration)} before the leader submits a team.")
    req = current_team_requirement()
    if req:
        facilitator(f"Team must include exactly {req} player{'s' if req != 1 else ''}.")
    game_state["phase"] = "proposal_discussion"
    start_phase_timer(duration, "proposal_discussion")
    queue_ai_discussion("proposal_discussion", leader=leader)
    broadcast_state()
    schedule_task(duration, begin_proposal_phase, leader)

if __name__ == "__main__":
    import socket
    ip = socket.gethostbyname(socket.gethostname())
    print(f"🌐 Lobby → http://{ip}:5000")
    socketio.run(app, host="0.0.0.0", port=5000)
