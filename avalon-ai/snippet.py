MISSION_STAGE_CONFIG = {
    "icebreaker": {
        "label": "Mission 1 - The Icebreaker Round",
        "neutral": {
            "default": [
                "It's early days, let's keep it loose and grab some data.",
                "We barely know anything yet; treat this like a warm-up run.",
                "Feels like an icebreaker mission, so I'm not stressing yet.",
            ],
            "merlin": [
                "I'll pretend I'm guessing like everyone else for now.",
            ],
            "assassin": [
                "I'm sitting back and studying the table on this opener.",
            ],
        },
        "analysis_prompts": {
            "default": [
                "Let's just get a clean read; success or fail gives us the first breadcrumb.",
            ],
        },
        "suspicion_lines": {
            "default": [
                "{target} feels like too bold of a pick this quick.",
                "I'd rather let {target} wait a round before we dial them in.",
            ],
            "merlin": [
                "Something about {target} makes me want to hold them back for a beat.",
            ],
            "assassin": [
                "If {target} jumps in immediately, I'm noting how they play it.",
            ],
        },
        "trust_lines": {
            "default": [
                "{target} gave me decent lobby vibes, so I'm okay giving them a spin.",
                "I'm fine letting {target} prove themselves on an opener.",
            ],
            "merlin": [
                "{target} felt grounded; I'd try them once without blinking.",
            ],
            "percival": [
                "{target} seems like a safe early anchor.",
            ],
        },
        "callouts": {
            "default": [
                "{target}, toss a light read out there-any gut lean?",
                "{target}, humor me with a quick pick so we keep it moving.",
            ],
            "merlin": [
                "{target}, help me sell a safe opener before time runs out.",
            ],
        },
        "vote_reasons": {
            "approve": {
                "default": [
                    "Looks harmless enough; I'm happy approving this to gather info.",
                    "I'll approve-early missions are for data anyway.",
                ],
            },
            "reject": {
                "default": [
                    "I'm rejecting just to keep us from sleepwalking through this.",
                    "I'll pass on this lineup; even openers should feel deliberate.",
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
    },
    "early_logic": {
        "label": "Mission 2 - Early Logic",
        "neutral": {
            "default": [
                "We at least have mission one to chew on now.",
                "Let's lean on the first success without getting lazy.",
                "We should mix familiar and fresh faces to test the waters.",
            ],
            "merlin": [
                "I'll frame this like simple deduction and not insider info.",
            ],
            "percival": [
                "I'm tracking who felt confident after that first mission.",
            ],
        },
        "analysis_prompts": {
            "default": [
                "Mission 1 succeeded, so we can keep one slot and audition a new one.",
                "Success gives us a baseline; let's poke at the edges now.",
            ],
        },
        "suspicion_lines": {
            "default": [
                "If {target} dodges being tested again, that will bug me.",
                "We should not crown {target} good just off one smooth mission.",
            ],
            "merlin": [
                "I'm gently side-eyeing {target}; something felt off in their recap.",
            ],
        },
        "trust_lines": {
            "default": [
                "Since {target} rode a success, I'm okay keeping them once more.",
                "{target} handled the opener fine; I'd recycle them with a tweak.",
            ],
            "servant": [
                "{target} felt genuine after the first mission debrief.",
            ],
        },
        "callouts": {
            "default": [
                "{target}, who from the first team do you still trust?",
                "{target}, give me one person you'd swap in or out.",
            ],
            "merlin": [
                "{target}, justify keeping that first mission core.",
            ],
        },
        "vote_reasons": {
            "approve": {
                "default": [
                    "I'm okay approving-this still leans on the successful combo.",
                    "Approve for now; the mix keeps our info flowing.",
                ],
                "merlin": [
                    "Approve from me; the numbers line up well enough.",
                ],
            },
            "reject": {
                "default": [
                    "Rejecting because we need a different read before it is too late.",
                    "I'll reject-feels like we are playing it too safe.",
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
    },
    "mid_turn": {
        "label": "Mission 3 - Mid Game Turning Point",
        "neutral": {
            "default": [
                "We have enough history to start drawing real lines now.",
                "We cannot ignore the mission trail; patterns are forming.",
                "Let's interrogate the fail without tunneling on one person.",
            ],
            "merlin": [
                "I need to look uncertain even if I see the story forming.",
            ],
            "assassin": [
                "I'm cataloging who sounds too confident about the fail.",
            ],
        },
        "analysis_prompts": {
            "default": [
                "Mission history says the failed group needs scrutiny without panic.",
                "Two missions in means logic trees matter-let's map them.",
            ],
        },
        "suspicion_lines": {
            "default": [
                "If {target} was on the fail, we need to stress-test them now.",
                "{target} keeps slipping into dangerous teams; I'm not loving it.",
            ],
            "merlin": [
                "On paper {target} is the common thread; I'm trying not to overplay it.",
            ],
            "assassin": [
                "{target} handled that fail chatter too smoothly for my taste.",
            ],
        },
        "trust_lines": {
            "default": [
                "{target} backed the clean team, so I'm inclined to lean on them.",
                "I keep seeing consistent logic from {target}; that earns a slot.",
            ],
            "percival": [
                "{target}'s logic matches what I'd expect from Merlin or a good ally.",
            ],
        },
        "callouts": {
            "default": [
                "{target}, walk me through your blame tree from that fail.",
                "{target}, if not them, who do you pin the fail on?",
            ],
            "assassin": [
                "{target}, you sounded sure before-double down for me?",
            ],
        },
        "vote_reasons": {
            "approve": {
                "default": [
                    "Approve from me; the logic threads line up with past success.",
                    "I'll approve-this mix clears the loudest accusations.",
                ],
                "merlin": [
                    "Approve because the numbers keep the suspect pairing apart.",
                ],
            },
            "reject": {
                "default": [
                    "Rejecting; it still leaves the fail duo untouched.",
                    "I vote no-this team doesn't answer mission two's questions.",
                ],
                "assassin": [
                    "Reject; I want to see which 'Merlin' replacement you pitch next.",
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
    },
    "high_tension": {
        "label": "Mission 4 - High Tension",
        "neutral": {
            "default": [
                "We are officially in crunch time-no sloppy teams.",
                "We should lean hard on proven combinations now.",
                "Every pick here telegraphs our read going into endgame.",
            ],
            "merlin": [
                "I have to steer harder without waving a Merlin flag.",
            ],
            "assassin": [
                "I'm listening for the voice that sounds too perfectly informed.",
            ],
        },
        "analysis_prompts": {
            "default": [
                "Three missions logged means the culprit pool is tight-let's use it.",
                "We cannot hand Evil another opening; lock the safest trio.",
            ],
        },
        "suspicion_lines": {
            "default": [
                "{target} keeps showing up before our fails-I'm done giving passes.",
                "We cannot afford {target} on the field again after that record.",
            ],
            "merlin": [
                "If {target} is still on the table, we are asking for another fail.",
            ],
            "morgana": [
                "Sure, blame {target}; it keeps everyone's eyes off the real issue.",
            ],
        },
        "trust_lines": {
            "default": [
                "{target} has the cleanest sheet; we anchor around them.",
                "If anyone deserves a slot now, it's {target}.",
            ],
            "percival": [
                "{target}'s logic still mirrors the real Merlin for me.",
            ],
        },
        "callouts": {
            "default": [
                "{target}, defend your pick like the game depends on it, because it does.",
                "{target}, who do you trust enough to bet the mission on?",
            ],
            "assassin": [
                "{target}, you are too calm - sell me the good plan you see.",
            ],
        },
        "vote_reasons": {
            "approve": {
                "default": [
                    "I am approving; this mirrors the only stable success we have.",
                    "Approve; the alternatives reintroduce the fail suspects.",
                ],
                "merlin": [
                    "Approve because this keeps the entire suspect block sidelined.",
                ],
            },
            "reject": {
                "default": [
                    "Reject; another fail here would lose the war.",
                    "Reject; this still keeps the probable saboteur involved.",
                ],
                "morgana": [
                    "Reject; if you are so sure, prove you are not faking a Merlin act.",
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
