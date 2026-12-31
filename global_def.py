import re

# define what is imported from file
__all__ = ["category_regex", "roles_regex", "action_dict", "death_message_dict", 
           "atk_state_map", "num_atk_states", "defense_state_map", "num_defense_states",
           "atk_flags", "innate_defense_dict",
           "getRoleDescriptor", "investigator_categories_dict", 
           "role_class_dict", "faction_dict",
           "res_name_map"]

# if you're curious how much I hate myself, the answer is yes
# *** this is stupid inefficient. I should probably think of a way to fix
category_regex = r'\A[A-Z]*\d*\b' #r'(\AJAL\b|\ATI\d*\b|\ATK\d*\b|\ATP\d*\b|\ATS\d*\b|\ART\d*\b|\AGF\b|\ARM\d*\b|\ANK\d*\b|\ANC\d*\b|\ANE\d*\b|\ARN\d*\b|\ARNT\d*\b|\bANY\d*\b)'
jailor_regex = r"\AJailor\b"
TI_regex = r"\AInvestigator\b|\ALookout\b|\AScientist\b|\ATracker\b"
TK_regex = r"\AMedic\b|\ATrapper\b|\AVeteran\b|\AVigilante\b"
TP_regex = r"\AAlchemist\b|\ABodyguard\b|\ACleric\b|\ADoctor\b"
TS_regex = r"\AEscort\b|\AMedium\b|\APriest\b|\ARetributionist\b|\ATransporter\b" # *** need to remove Retri?
RT_regex = TI_regex + r"|" + TK_regex + r"|" + TP_regex + r"|" + TS_regex
mafia_regex = r"\ABlackmailer\b|\AConsigliere\b|\AConsort\b|\ACourier\b|\ADisguiser\b|\AGodfather\b|\AJanitor\b|\AMafioso\b|\AShapeshifter\b|\AStalker\b"
NK_regex = r"\AArsonist\b|\ASerial Killer\b|\AWerewolf\b"
NE_regex =  r"\ALifebinder\b|\ANecromancer\b|\AWitch\b"
NC_regex = r"\AAmnesiac\b|\ADoomsayer\b|\AExecutioner\b|\AJester\b"
roles_regex = jailor_regex + r"|" + RT_regex + r"|" + mafia_regex + r"|" + NK_regex + r"|" + NE_regex + r"|" + NC_regex

# define priorities for various action keywords
# if an action keyword gets changed, it needs to be changed here and in the role(s) that utilizes it
action_prio = 0
def autoIncrementPrio():
    global action_prio 
    action_prio = action_prio + 1
    return action_prio

action_dict = {
    "arming" : {"priority" : autoIncrementPrio(),
                     "is_visit" : 0,
                     "max_targets" : 1,
                     "targeted" : 1
    },
    "acting for" : {"priority" : autoIncrementPrio(),
                         "is_visit" : 0,
                         "max_targets" : 1,
                         "targeted" : 1
    },
    "seancing" : {"priority" : autoIncrementPrio(),
                     "is_visit" : 0,
                     "targeted" : 1
    },
    "activating" : {"priority" : autoIncrementPrio(), 
                     "is_visit" : 0,
                     "targeted" : 1
    }, # this is listed alongside saves in the info doc, but it is treated as a transcendent action
    "drinking potion" : {"priority" : autoIncrementPrio(), 
                         "is_visit" : 0,
                         "targeted" : 0
    },
    "igniting" : {"priority" : autoIncrementPrio(),
                     "is_visit" : 0,
                     "targeted" : 0
    },
    "dooming" : {"priority" : autoIncrementPrio(),
                         "is_visit" : 0,
                         "max_targets" : 3,
                         "targeted" : 0 # *** ?
    },
    "haunting" : {"priority" : autoIncrementPrio(),
                     "is_visit" : 0,
                     "max_targets" : 1,
                     "targeted" : 0  # *** ?
    },
    "reviving" : {"priority" : autoIncrementPrio(), # *** reviving can't be blocked, so it should be transcendent
                     "is_visit" : 0,
                     "max_targets" : 1,
                     "targeted" : 1
    },
    # ***Exe target switching
    "jailing" : {"priority" : autoIncrementPrio(),
                     "is_visit" : 1,
                     "max_targets" : 1,
                     "targeted" : 1
    },
    "alerting" : {"priority" : autoIncrementPrio(),
                     "is_visit" : 0,
                     "targeted" : 0
    },
    "transporting" : {"priority" : autoIncrementPrio(),
                     "is_visit" : 1,
                     "max_targets" : 2,
                     "targeted" : 1
    },
    "resolve_transporting" : {"priority" : autoIncrementPrio(),
                     "is_visit" : 0,
                     "targeted" : 0
    },
    "trapping" : {"priority" : autoIncrementPrio(),
                     "is_visit" : 1,
                     "max_targets" : 2,
                     "targeted" : 1
    },
    "trapping_atk" : {"priority" : autoIncrementPrio(),
                         "is_visit" : 0,
                         "targeted" : 0
        },
    "hallowing" : {"priority" : autoIncrementPrio(),
                     "is_visit" : 1,
                     "max_targets" : 1,
                     "targeted" : 1
    },
    "controlling" : {"priority" : autoIncrementPrio(),
                     "is_visit" : 1,
                     "max_targets" : 1,
                     "targeted" : 1,
                     "hallow_cancels" : 1
    },
    "blocking" : {"priority" : autoIncrementPrio(),
                     "is_visit" : 1,
                     "max_targets" : 1,
                     "targeted" : 1
    },
    "remembering" : {"priority" : autoIncrementPrio(),
                     "is_visit" : 0,
                     "targeted" : 0
    },
    "disguising" : {"priority" : autoIncrementPrio(),
                     "is_visit" : 1,
                     "max_targets" : 2,
                     "targeted" : 1,
                     "hallow_cancels" : 1
    },
    "resolve_disguising" : {"priority" : autoIncrementPrio(),
                     "is_visit" : 0,
                     "targeted" : 0
    },
    "protecting" : {"priority" : autoIncrementPrio(),
                     "is_visit" : 1,
                     "max_targets" : 1,
                     "targeted" : 1
    },
    "counterattacking" : {"priority" : autoIncrementPrio(), # used to create Bodyguard counterattack 
                             "is_visit" : 0,
                             "targeted" : 0
            },
    "sacrificing" : {"priority" : autoIncrementPrio(), # used to create the attack on Bodyguards 
                         "is_visit" : 0,
                         "targeted" : 0
        },
    "saving" : {"priority" : autoIncrementPrio(),
                     "is_visit" : 1,
                     "max_targets" : 1,
                     "targeted" : 1
    },
    "self-saving" : {"priority" : autoIncrementPrio(),
                     "is_visit" : 0,
                     "targeted" : 0 
    },
    "drinking potion" : {"priority" : autoIncrementPrio(),
                     "is_visit" : 0,
                     "targeted" : 0
    },
    "delivering to" : {"priority" : autoIncrementPrio(),
                     "is_visit" : 1,
                     "targeted" : 1
    },
    "blessing" : {"priority" : autoIncrementPrio(),
                     "is_visit" : 0,
                     "max_targets" : 1,
                     "targeted" : 0
    },
    "vesting" :{"priority" : autoIncrementPrio(),
                     "is_visit" : 0,
                     "targeted" : 0 
    },
    "dousing" : {"priority" : autoIncrementPrio(),
                     "is_visit" : 1,
                     "targeted" : 1
    },
    "blackmailing" : {"priority" : autoIncrementPrio(),
                     "is_visit" : 1,
                     "max_targets" : 1,
                     "targeted" : 1,
                     "hallow_cancels" : 1
    },
    "investigating" : {"priority" : autoIncrementPrio(),
                     "is_visit" : 1,
                     "max_targets" : 1,
                     "targeted" : 1
    },
    "exact_investigating" : {"priority" : action_prio, # *** same as above. Verify functionality
                         "is_visit" : 1,
                         "max_targets" : 1,
                         "targeted" : 1,
                         "hallow_cancels" : 1
    },
    "category_investigating" : {"priority" : autoIncrementPrio(),
                         "is_visit" : 1,
                         "max_targets" : 1,
                         "targeted" : 1
    },
    "checking" : {"priority" : autoIncrementPrio(),
                     "is_visit" : 0,
                     "max_targets" : 1,
                     "targeted" : 0
    },
    "binding" : {"priority" : autoIncrementPrio(),
                         "is_visit" : 1,
                         "max_targets" : 2,
                         "targeted" : 1,
                         "hallow_cancels" : 1
    },
    "shooting" : {"priority" : autoIncrementPrio(),
                         "is_visit" : 1,
                         "max_targets" : 1,
                         "targeted" : 1
    },
    "loading" : {"priority" : autoIncrementPrio(),
                         "is_visit" : 0,
                         "targeted" : 0
    },
    "killing" : {"priority" : autoIncrementPrio(),
                    "is_visit" : 1,
                    "max_targets" : 1,
                    "targeted" : 1
    }, 
    "mafioso_killing" : {"priority" : autoIncrementPrio(),
                    "is_visit" : 1,
                    "max_targets" : 1,
                    "targeted" : 1
    },  
    "general_killing" : {"priority" : autoIncrementPrio(),
                    "is_visit" : 1,
                    "max_targets" : 1,
                    "targeted" : 1
    },   
    "cleaning" : {"priority" : autoIncrementPrio(),
                     "is_visit" : 1,
                     "max_targets" : 1,
                     "targeted" : 1,
                     "hallow_cancels" : 1
    },
    "stabbing" : {"priority" : autoIncrementPrio(),
                     "is_visit" : 1,
                     "max_targets" : 1,
                     "targeted" : 1
    },
    "mauling" : {"priority" : autoIncrementPrio(),
                     "is_visit" : 1,
                     "max_targets" : 1,
                     "targeted" : 1
    },
    "mauling_visitor" : {"priority" : autoIncrementPrio(),
                         "is_visit" : 0,
                         "targeted" : 0
    },
    "executing" : {"priority" : autoIncrementPrio(),
                     "is_visit" : 0,
                     "targeted" : 0
    },
    "resolve_death_delivering" : {"priority" : autoIncrementPrio(),
                         "is_visit" : 0,
                         "targeted" : 0
    },
    "tracking" : {"priority" : autoIncrementPrio(),
                         "is_visit" : 1,
                         "max_targets" : 1,
                         "targeted" : 1
    },
    "watching" : {"priority" : autoIncrementPrio(),
                        "is_visit" : 1,
                        "max_targets" : 1,
                        "targeted" : 1
    },
    "stalking" : {"priority" : autoIncrementPrio(),
                        "is_visit" : 1,
                        "max_targets" : 1,
                        "targeted" : 1,
                        "hallow_cancels" : 1
    },
    "resolve_attacking" : {"priority" : autoIncrementPrio(), 
                                "is_visit" : 0,
                                "targeted" : 0
    },
    "hexing" : {"priority" : autoIncrementPrio(),
                                    "is_visit" : 0, # ***
                                    "max_targets" : 1,
                                    "targeted" : 1
    },
    "resolve_hexing" : {"priority" : autoIncrementPrio(),
                                    "is_visit" : 0,
                                    "max_targets" : 0,
                                    "targeted" : 0
    },
    "death_delivering" : {"priority" : autoIncrementPrio(),
                                    "is_visit" : 0,
                                    "targeted" : 1
    },
    "resolve_binding" : {"priority" : autoIncrementPrio(),
                     "is_visit" : 0,
                     "targeted" : 0
    },
    "resolve_observing" : {"priority" : autoIncrementPrio(),
                         "is_visit" : 0,
                         "targeted" : 0
    },
    "resolve_hallowing" : {"priority" : autoIncrementPrio(),
                             "is_visit" : 0,
                             "targeted" : 0
    },
    "dying from guilt" : {"priority" : autoIncrementPrio(),
                         "is_visit" : 0,
                         "targeted" : 0
    },
    "wiretapping" : {"priority" : autoIncrementPrio(),
                         "is_visit" : 0,
                         "targeted" : 1
    },
}

# *** Eventually implement for automatic priority indexing
#priority_num = 0
#for action in action_dict:
#    if action_dict[action]["priority"] == 0:
#        priority_num += 1
#   action_dict[action]["priority"] = priority_num

death_message_dict = {
    "alerting" : "killed by an alert",
    "trapping_atk" : "killed by a Trapper",
    "sacrificing" : "died protecting someone", # for use to set BG's message
    "counterattacking" : "killed by a Bodyguard", # *** verify
    "protecting" : "killed by a Bodyguard", # *** not sure this is right
    "general_killing" : "killed by a member of the Mafia",
    "mafioso_killing" : "killed by a member of the Mafia",
    "shooting" : "shot by a member of the Town",
    "stabbing" : "stabbed by a Serial Killer",
    "mauling" : "mauled by the Werewolf",
    "mauling_visitor" : "mauled by the Werewolf",
    "igniting" : "ignited by an Arsonist",
    "resolve_binding" : "life-bound to someone that died",
    "hexing" : "hexed by a Necromancer",
    "executing" : "executed by the Jailor",
    "dying from guilt" : "died of guilt"
}

# define attack characteristics flag: 0bABCDE
# A is 1 if is stopped by an Mafia shield
# B is 1 if is stopped by an NE/NC shield
# C is 1 if it is stopped by Night Immunity (C and B should always be the same)
# D is 1 if it is stopped by maul immunity
# E is 1 if it is stopped by vest
# order here only (currently) matters for vest relative to shield for Necro. Ordered with priority from D to A. 
atk_flags = {
    "general_killing" : 0b11101,
    "mafioso_killing" : 0b11101,
    "alerting" : 0b00000,
    "trapping_atk" : 0b00000,
    "sacrificing" : 0b00000,
    "counterattacking" : 0b00000,
    "shooting" : 0b00101,
    "stabbing" : 0b11101,
    "mauling" : 0b11010,
    "mauling_visitor" : 0b11010
}

# some inefficiency but means I don't have to have these listed in the correct order, just in case
# *** do I need mauling_visitor here? I don't actually know
atk_actions = [atk for atk in atk_flags]
atk_priority = [action_dict[atk]["priority"] for atk in atk_actions]
atk_actions = [atk for _, atk in sorted(zip(atk_priority, atk_actions))]
atk_state_map = {}
for priority_ind, atk in enumerate(atk_actions):
    atk_state_map[priority_ind] = atk
    atk_state_map[atk] = priority_ind # this feels really weird but seems the best way to do it? Both directions are used
    # *** actually I think I may never use the word. might be able to remove this
    # this being a dict mapping order means I should just use a list as well if I remove if going both ways
num_atk_states = len(atk_actions)

innate_defense_dict = {
    "mafia_shield" : 0b10000, # *** remove I think
    "shield" : 0b01000,
    "night_immune" : 0b00100,
    "maul_immune" : 0b00010,
    "vest" : 0b00001
}

# *** vesting should not be a defense state, the action should create a night immune attribute
defense_actions = ["protecting", "saving", "self-saving", "blessing"] # *** saving and activating have the same priority. Activating needs to queue object as a save
defense_priority = [action_dict[defense]["priority"] for defense in defense_actions]
defense_actions = [defense for _, defense in sorted(zip(defense_priority, defense_actions))]
defense_state_map = {}
for priority_ind, defense in enumerate(defense_actions):
    defense_state_map[priority_ind] = defense
    defense_state_map[defense] = priority_ind
num_defense_states = len(defense_actions)
# *** ok, I think there must be a better way to do this; namely, make saving/activating the same priority and the states 
# go by priority, I think? Leaving for now but should fix this later
# *** the above would require a queue mapping to a different action, because activating has its priority to avoid
# transport and block issues
defense_actions.append("activating") # being added so it maps to resolve_defending, but is not its own state
defense_actions.append("drinking potion")

def startsWVowel(text):
    if(re.match(r'\A[AEIOUaeiou]',text)):
        return 1
    else:
        return 0

def getRoleDescriptor (role_name): 
    if "unique" in role_class_dict[role_name]:
        descriptor = "the "
    elif startsWVowel(role_name):
        descriptor = "an "
    else:
        descriptor = "a "
    descriptor = descriptor + role_name
    
    return descriptor

investigator_categories = [
    #["Jailor", "Scientist", "Bodyguard", "Godfather", "Arsonist", "Jester"],
    #["Medium", "Doctor", "Janitor", "Shapeshifter", "Serial Killer", "Amnesiac"],
    ["Scientist", "Bodyguard", "Shapeshifter", "Arsonist", "Jester"],
    ["Medium", "Doctor", "Janitor", "Serial Killer", "Amnesiac"],
    #["Lookout", "Tracker", "Medic", "Stalker", "Werewolf", "Executioner"],
    ["Lookout", "Tracker", "Medic", "Stalker", "Werewolf", "Doomsayer"],
    ["Investigator", "Veteran", "Vigilante", "Consigliere", "Mafioso", "Necromancer"],
    ["Transporter", "Alchemist", "Trapper", "Courier", "Disguiser", "Lifebinder"],
    ["Escort", "Priest", "Cleric", "Blackmailer", "Consort", "Ritualist", "Witch"]
    #["Escort", "Retributionist", "Cleric", "Blackmailer", "Consort", "Ritualist", "Witch"]
]

investigator_categories_dict = {}

for category in investigator_categories: # building the categories dictionary like this should mean all that ever needs to be changed is investigator_categories
    if(startsWVowel(category[0])):
        invest_result = "an"
    else:
        invest_result = "a"

    for i in range(len(category)):
        if (i != (len(category) - 1)):
            invest_result = invest_result + " " + category[i]
            invest_result = invest_result + ","
        else:
            invest_result = invest_result + " or " + category[i]
    
    for role in category:
        investigator_categories_dict[role] = invest_result   

role_class_dict = {
    "Jailor" : {"actions" : ["jailing"],
                "faction" : "Town",
                "perpetuated" : {"cannot_execute" : 1, "executions" : 3}
    },

    "Investigator" : {"actions" : ["investigating"],
                "faction" : "Town"
    },

    "Lookout" : {"actions" : ["watching"],
                "faction" : "Town"
    },

    "Scientist" : {"actions" : ["checking"],
                "faction" : "Town"
    },

    "Tracker" : {"actions" : ["tracking"],
                "faction" : "Town"
    },

    "Alchemist" : {"actions" : [],
                "faction" : "Town",
                "perpetuated" : {"delivered_potions" : {}}
    },

    "Bodyguard" : {"actions" : ["protecting"],
                "faction" : "Town",
                "perpetuated" : {"vest" : 1}
    },

    "Cleric" : {"actions" : ["blessing"],
                "faction" : "Town",
                "perpetuated" : {"self-bless" : 1, "last_bless" : "N"}
    },

    "Doctor" : {"actions" : ["saving"],
                "faction" : "Town",
                "perpetuated" : {"self-save" : 1}
    },

    "Escort" : {"actions" : ["blocking"],
                "faction" : "Town",
                "immunities" : ["blocking"]
    },

    "Medium" : {"actions" : [],
                "faction" : "Town",
                "perpetuated" : {},
                "unique" : 1
    },

    # *** Retri removed?
    #"Retributionist" : {"actions" : ["reviving"], # *** May eventually want to place conditionals on this, idk
    #            "faction" : "Town",
    #            "unique" : 1
    #},
    "Priest" : {"actions" : ["hallowing"],
                "faction" : "Town",
                "perpetuated" : {"self-hallow" : 1}
    },

    "Transporter" : {"actions" : ["transporting"],
                "faction" : "Town"
    },

    "Medic" : {"actions" : [],
                "faction" : "Town",
                "perpetuated" : {"lim_action" : 1, "self-save" : 1, "bullets" : 1, "loaded": 0}
    },

    "Trapper" : {"actions" : [],
                "faction" : "Town",
                "perpetuated" : {"num_traps" : 2, "traps_landed" : set(), "kill" : 0}
    },

    "Veteran" : {"actions" : [],
                "faction" : "Town",
                "perpetuated" : {"alerts" : 3,"vest" : 1},
                "unique" : 1
    },

    "Vigilante" : {"actions" : [],
                "faction" : "Town",
                "perpetuated" : {"bullets" : 3, "loaded" : 0}
    },

    "Godfather" : {"actions" : ["killing"],
                "faction" : "Mafia",
                "night_immune" : 1,
                "unique" : 1
    },

    "Blackmailer" : {"actions" : ["blackmailing"],
                "faction" : "Mafia"
    },

    "Consigliere" : {"actions" : ["investigating"],
                "faction" : "Mafia"
    },

    "Consort" : {"actions" : ["blocking"],
                "faction" : "Mafia",
                "immunities" : ["blocking"] # *** functionality is no longer used, might come back, re-assess later
    },

    "Courier" : {"actions" : ["transporting"],
                "faction" : "Mafia",
                "perpetuated" : {"kill-transport" : 1}
    },

    "Disguiser" : {"actions" : ["disguising"],
                "faction" : "Mafia",
                "perpetuated" : {"active_disguise" : [-1, -1]},
                "unique" : 1
    },

    "Janitor" : {"actions" : [],
                "faction" : "Mafia",
                "perpetuated" : {"cleans" : 3},
                "unique" : 1
    },

    "Mafioso" : {"actions" : [],
                "faction" : "Mafia",
                "perpetuated" : {"shot" : 1},
                "unique" : 1
    },
    "Ritualist" : {"actions" : [],
                    "faction" : "Mafia",
                    "perpetuated" : {"incant" : 2},
                    "unique" : 1
        },
    "Shapeshifter" : {"actions" : [],
                "faction" : "Mafia",
                "perpetuated" : {"action" : 1}
    },

    "Stalker" : {"actions" : ["stalking"],
                "faction" : "Mafia"
    },

    "Arsonist" : {"actions" : ["dousing"],
                "faction" : "NK",
                "night_immune" : 1,
                "perpetuated" : {"douses" : [], "first_douse" : 1} # *** douses can be a set
    },

    "Serial Killer" : {"actions" : ["stabbing"],
                "faction" : "NK",
                "night_immune" : 1,
    },

    "Werewolf" : {"actions" : [],
                "faction" : "NK",
                "night_immune" : 1,
                "unique" : 1
    },

    "Lifebinder" : {"actions" : ["binding"],
                "faction" : "NE",
                "perpetuated" : {"shield" : 1}
    },

    "Necromancer" : {"actions" : [],
                "faction" : "NE",
                "perpetuated" : {"dead_roles" : {}, "shield" : 1}
    },

    "Witch" : {"actions" : ["controlling"],
                "faction" : "NE",
                "perpetuated" : {"shield" : 1}
    },

    "Amnesiac" : {"actions" : ["remembering"],
                "faction" : "non-Town",
                "perpetuated" : {"shield" : 1}
    },

    "Executioner" : {"actions" : [],
                "faction" : "non-Town",
                "perpetuated" : {"switch" : 1, "target" : None}
    },
    "Doomsayer" : {"actions" : [],
                    "faction" : "non-Town",
                    "perpetuated" : {"shield" : 1}
    },
    "Jester" : {"actions" : [],
                "faction" : "non-Town"
    }
}

faction_dict = { # might add more to this, primarily just Town/non-Town distinguisher is needed in several cases
    "Town" : 1,
    "non-Town" : 2,
    "NE" : 3,
    "Mafia" : 4,
    "NK" : 5
}

res_name_map = {
    "tracking" : "observing",
    "watching" : "observing",
    "stalking" : "observing"
}

for atk in atk_actions:
    res_name_map[atk] = "attacking"

for defense in defense_actions:
    res_name_map[defense] = "defending"
    
#queued_name_map = {
#    "transporting" : "paradoxes",
#    "self-trapping" : "paradoxes",
#    "controlling" : "paradoxes",
#    "blocking" : "paradoxes",
#    "hallowing" : "paradoxes",
#    "trapping" : "paradoxes"
#}