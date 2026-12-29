import re
import sys
from global_def import faction_dict
from global_def import role_class_dict
from global_def import action_dict
from global_def import startsWVowel
from global_def import innate_defense_dict

# define what is imported from file
__all__ = ["player", 
           "alchClass", "bodyguardClass", "clericClass", "docClass",
           "vigiClass", "medicClass", "veteranClass", 
           "mafiaFactionClass", "RMClass", "janitorClass", "mafiosoClass", "craigClass",
           "werewolfClass",
           "necroClass", 
           "amneClass", "doomClass",
           "player_class_map"]       

class player:  
    def __init__(self, player_name, player_num, role_name, night_num = 0, perpetuated_element = None): 
# region Function: player.__init__ 
##############################################################################################################################
# Class: player
# in:
# str player_name: player's name
# int player_num: player's ordered number in the game.players list
# str role_name: player's role
# int night_num: night number for the evaluation. default 0 for game initialization
# ***Elem perpetuated_element: XML tree element for perpetuated player information. default to None for game initialization
#
# out: None
#
# Description:
# Initializes player class object. 
# When initializing the game (perpetuated_element defaulted to None), sets common perpetuated values appropriately
# and pulls role-specific perpetuated variables from role_class_dict by calling self.updatedPerpetuated() method. 
# When evaluating a night, reads all perpetuated information in perpetuated_element by calling self.readFromXML on all 
# common fields and self.updatePerpetuated() for all class-dependent fields.
##############################################################################################################################
# endregion 
        self.player_name = player_name

        ## non-perpetuated class variables for evaluating night actions
        self.actions = []
        self.blackmailed = 0
        self.blocked = 0 
        self.controlled = 0
        self.hallowed = 0 # *** name is weird, idc about that so much, but this may not need to be set unless it actually
        self.immunities = []
        #self.jailed = 0
        self.player_num = player_num # *** I might want to use player_num instead of passing players/names in a lot of places
        self.role_name = role_name
        self.trappers_targeting = []
        self.visitors = []
        self.wiretapped = 0
        self.notifications = []

        ## role-dependent variables
        self.faction = faction_dict[role_class_dict[role_name]["faction"]]
        self.innate_defense = 0b00000
        if role_class_dict[role_name].get("night_immune", 0):
            self.innate_defense |= (innate_defense_dict["night_immune"])
        self.action_keywords_dict = {}
        self.action_slots = [[1]] 
        # the inner list is my bootleg way of making this basically a pointer. The inner list can be saved as a memory location pointed to
        # by self.action_keywords_dict[keyword]["act_slots"], which lets multiple keywords pull from the same slot
        self.all_actions_regex = None

        # perpetuated class variables for evaluating night actions
        if(perpetuated_element):
            self.perpetuated = perpetuated_element
            self.active_immunities = set(perpetuated_element["gained_temp_immunities"])
            self.perpetuated["gained_temp_immunities"] = set()
            
        else:
            self.perpetuated = {
                "appearance" : self.player_num,
                "doused_by" : [],
                "living_status" : 1,
                "gained_temp_immunities" : set()
            }

            if("perpetuated" in role_class_dict[self.role_name]):
                self.populatePerpetuated()

        if "potions" in self.perpetuated:
            self.action_slots.append([self.perpetuated["potions"]])
            player.addAction(self, "drinking potion", [self.action_slots[-1]])

        if("immunities" in role_class_dict[self.role_name]):
            for immunity in role_class_dict[self.role_name]["immunities"]:
                self.immunities.append(immunity) 

        match (role_name):
            # *** I think add check for [] in role_class_dict["actions"] before case statement, so the default
            # doesn't need to check against all these cases every time
            case 'Jailor':
                if(self.perpetuated["cannot_execute"] | (self.perpetuated["executions"] < 1)):
                    self.addAction("jailing")
                else:
                    self.addAction("jailing")
                    self.addAction("executing")
            case 'Arsonist':
                if(self.perpetuated["first_douse"]):
                    self.addAction("dousing",2)
                else:
                    self.addAction("dousing",1)

                if(self.perpetuated["douses"]):
                    self.addAction("igniting",len(self.perpetuated["douses"]))
                    #if(night_num == 3): # temporary or permanent removal for re-work
            case 'Jester':
                if night_num == 1:
                    self.addAction("vesting")
                if self.perpetuated["living_status"] == 0: # *** this needs an actual condition
                    self.addAction("haunting")
            case _:
                for static_action in role_class_dict[self.role_name]["actions"]:
                    player.addAction(self, static_action, act_slots=[self.action_slots[0]])

    def addAction(self, keyword, act_slots = None, max_targets = None):
    # region Function: player.addAction
    ##############################################################################################################################
    # Class: player
    # in:
    # str keyword: Action keyword to be added to action_keywords_dict
    # list list [default None] act_slots: list containing the locations in self.action_slots that determine 
    #                                if the player can take a connected action again. 
    #                                Ex. player.action_slots = [[1], [2], [1]], pass [player.action_slots[0], player.action_slots[1]]
    #                                for act_slots and the player will be able to take the given action once due to map to slot at [0], 
    #                                but can take some other action mapped to player.action_slots[1] still.
    #                                If not provided, automatically maps to player.action_slots[0], which is the role's general action.
    # int [default None] max_targets: Maximum number of targets available to be selected for this action. If not provided, will default 
    #                                to the role's maximum targets as defined in action_dict, and if not defined there defaults to 0.
    #
    # out:
    # None
    # Description:
    # Creates entry in player.action_keywords_dict for a provided action keyword.
    # Dict structure will be: {keyword : {'max_targets' : max_targets, 'act_slots' : act_slots}}
    ##############################################################################################################################
    # endregion
        if keyword not in self.action_keywords_dict:
            if max_targets is None:
                if "max_targets" in action_dict[keyword]:
                    max_targets = action_dict[keyword]["max_targets"]
                else:
                    max_targets = 0
            self.action_keywords_dict[keyword] = {"max_targets" : max_targets}
        else:
            sys.exit("Internal Error: " + self.role_name + " class calling addAction twice for same keyword: " + keyword)

        if act_slots:
            self.action_keywords_dict[keyword]["act_slots"] = act_slots

        else:
            self.action_keywords_dict[keyword]["act_slots"] = [self.action_slots[0]]

    def playerQueueAction(self, keyword):

        for act_slot in self.action_keywords_dict[keyword]["act_slots"]:
            if act_slot[0]:
                act_slot[0] -= 1
            else:
                sys.exit("Error, attempted overqueueing of actions for " + self.player_name)

    def setActionRegex(self):
        self.all_actions_regex = r"not acting"
        for keyword in self.action_keywords_dict:
            self.all_actions_regex = self.all_actions_regex + r"|" + keyword

    # *** If I do need variable inputs for the act function, I can define number of input arguments in roles_dict maybe?
    def act(self, action_obj):
        # *** I may do error checking on actions here instead of when creating the action objects, idk
        return 1

    def removeInnateDefense(self, value):
        self.innate_defense -= value

    ## Player Class Helper Functions
    def populatePerpetuated (self):
    # region Function: player.updatePerpetuated()
    ##############################################################################################################################
    
    # Class: player
    # in:
    #   None
    # out:
    #   None
    # Description: 
    #   Use role_class_dict for the given role name to iterate through all expected items on the perpetuated list. 
    #   Set each to the default value  from role_class_dict. 
    ##############################################################################################################################
    # endregion
        for expected_elem, default_value in role_class_dict[self.role_name]["perpetuated"].items():
            self.perpetuated[expected_elem] = default_value 

    def gainPotion(self, init = 0):
        if not init:
            self.notifications.append("You now have a potion!")

        if "potions" in self.perpetuated:
            self.perpetuated["potions"] += 1
        else:
            self.perpetuated["potions"] = 1
            
class priestClass (player):
    def act(self, action_obj):
        if re.match("h", action_obj.action):
            if action_obj.targets[0] is self: 
                if self.perpetuated["self-hallow"]:
                    self.perpetuated["self-hallow"] = 0
                else:
                    sys.exit("Error, Priest " + self.player_name + " attempting to hallow self after doing so already.")

class alchClass (player):
    def __init__(self, player_name, player_num, role_name, night_num = 0, perpetuated_element = None):
        super().__init__(player_name, player_num, role_name, night_num, perpetuated_element)
        if night_num == 0:
            self.perpetuated["potions"] = 1 # start with self potion

        elif self.perpetuated["living_status"]: # *** ehh this needs fixed generally
            if night_num <= 2:
                self.addAction("delivering to", max_targets=2)
            else:
                self.addAction("delivering to", max_targets=1)

            if self.perpetuated["delivered_potions"]:
                self.action_slots.append([1])
                self.addAction("activating", act_slots = [self.action_slots[-1]], max_targets=len(self.perpetuated["delivered_potions"]))

    def act(self, action_obj):
        if action_obj.action == "delivering to":
                for target in action_obj.targets:
                    if target is self:
                        sys.exit("Error in alchClass.act(): " + self.player_name + " attempting to give potion to self.")

# Medium stuff
# *** this actually needs to be wrapped up in the blocking/controlling resolution, but it's fine for now
    #if action_obj.targets[0] == action_obj.player:
    #    if action_obj.player.perpetuated["self-hallow"]:
    #        action_obj.player.perpetuated["self-hallow"] = 0
    #    else:
    #        sys.exit("Error, indicated self-hallow when unavailable.")

class bodyguardClass (player): 
    def __init__(self, player_name, player_num, role_name, night_num = 0, perpetuated_element = None):
        super().__init__(player_name, player_num, role_name, night_num, perpetuated_element)
        if(self.perpetuated["vest"]):
            self.addAction("vesting")

    def act(self, action_obj):
        match action_obj.action:
            case "vesting":
                self.perpetuated["vest"] = 0
            case _:
                pass
        return 1

class clericClass (player): 
    def __init__(self, player_name, player_num, role_name, night_num = 0, perpetuated_element = None):
        super().__init__(player_name, player_num, role_name, night_num, perpetuated_element)
        if perpetuated_element:
            self.last_bless = self.perpetuated["last_bless"]
            self.perpetuated["last_bless"] = "N"
        
    def act(self, action_obj):
        if self.last_bless != action_obj.targets[0]:
            if action_obj.targets[0] == "Cleric":
                if self.perpetuated["self-bless"]:
                    self.perpetuated["self-bless"] = 0
                else:
                    sys.exit("Error, " + self.player_name + " attempting to bless Cleric a 2nd time.")
            self.perpetuated["last_bless"] = action_obj.targets[0]
        else:
            sys.exit("Error, " + self.player_name + " attempting to bless same role on consecutive nights.")
        return 1

class docClass (player):
    def __init__(self, player_name, player_num, role_name, night_num = 0, perpetuated_element = None):
        super().__init__(player_name, player_num, role_name, night_num, perpetuated_element)

        if self.perpetuated["self-save"]:
            self.addAction("self-saving")

    def act(self, action_obj):
        match action_obj.action:
            case "saving":
                if action_obj.targets_player_num != self.player_num:
                    return 1
                else:
                    sys.exit("Error in docClass.act: " + self.player_name + " self-saving without using self-save action.") # *** needs tested
            case "self-saving":
                self.perpetuated["self-save"] = 0

class medicClass (player): 
    def __init__(self, player_name, player_num, role_name, night_num = 0, perpetuated_element = None):
        super().__init__(player_name, player_num, role_name, night_num, perpetuated_element)

        if not ((night_num - 1) % 2):
            self.perpetuated["lim_action"] = 1

        if self.perpetuated["lim_action"]:
            self.addAction("saving")

            if self.perpetuated["self-save"]:
                self.addAction("self-saving")

            if self.perpetuated["loaded"]:
                self.addAction("shooting")

        if self.perpetuated["bullets"]: # and not self.perpetuated["loaded"]: # Medic only has one bullet so extra and condition not necessary                     
            self.addAction("loading")

    def act(self, action_obj):
        match action_obj.action:
            case "loading":
                self.perpetuated["bullets"] -= 1
                self.perpetuated["loaded"] = 1
            case "saving":
                self.perpetuated["lim_action"] = 0
            case "self-saving": 
                self.perpetuated["lim_action"] = 0
                self.perpetuated["self-save"] = 0 # *** Implement restore self-save on success in kill resolution?
            case "shooting":
                self.perpetuated["lim_action"] = 0
                self.perpetuated["loaded"] = 0
            case _:
                return 0

        return 1

class trapperClass (player): 
    def __init__(self, player_name, player_num, role_name, night_num = 0, perpetuated_element = None):
        super().__init__(player_name, player_num, role_name, night_num, perpetuated_element)
        if perpetuated_element:
            self.perpetuated["traps_landed"] = set(self.perpetuated["traps_landed"])
        
        if self.perpetuated["kill"]:
            self.addAction("trapping",  max_targets=1)
        else:
            self.addAction("trapping", max_targets=2)
    
class veteranClass (player): 
    def __init__(self, player_name, player_num, role_name, night_num = 0, perpetuated_element = None):
        super().__init__(player_name, player_num, role_name, night_num, perpetuated_element)
        if self.perpetuated["alerts"] > 0:
            if night_num > 1:
                self.addAction("alerting")
            if self.perpetuated["vest"]:
                self.addAction("vesting")

    def act(self, action_obj):
        match action_obj.action:
            case "alerting":
                self.perpetuated["alerts"] -= 1

            case "vesting":
                self.perpetuated["alerts"] -= 1
                self.perpetuated["vest"] = 0

        return 1

class vigiClass (player): 
    def __init__(self, player_name, player_num, role_name, night_num = 0, perpetuated_element = None):
        super().__init__(player_name, player_num, role_name, night_num, perpetuated_element)

        if self.perpetuated["bullets"] > 0 and not self.perpetuated["loaded"]:
            self.addAction("loading")
        elif self.perpetuated["loaded"]:
            self.addAction("shooting")

    def act(self, action_obj):
            match action_obj.action:
                case "loading":
                    self.perpetuated["bullets"] -= 1
                    self.perpetuated["loaded"] = 1
                case "shooting":
                    self.perpetuated["loaded"] = 0
                case _:
                    return 0
    
            return 1 

class mafiaFactionClass:
    def __init__(self, living_mafia_dict, night_num, wiretaps_available):
        self.members_dict = living_mafia_dict
        for member in self.members_dict:
            self.members_dict[member].mafia_obj = self

        self.player_name = "Mafia" # can get used in error messages
 
        if night_num != 0 and night_num <= 2:
            self.first_attacks_on_shield = []
            self.first_atk_priority = 99

            self.shield = self.members_dict[next(iter(self.members_dict))].perpetuated["shield"]
        
        self.actions = []
        self.mafia_kill_targets = set()
        
        self.action_keywords_dict = {}
        self.action_slots = []
        self.addAction("arming")
        self.addAction("killing")
        self.all_actions_regex = None

        if wiretaps_available:
            self.addAction("wiretapping", max_targets=len(self.members_dict))

    def act(self, action_obj):
        return 1

    def addAction(self, keyword, max_targets = 1): # pass slot_sets = [0] for general action
        # have left the normal addAction functionality commented out for if it's needed at some point, idk
        if keyword not in self.action_keywords_dict:
            #if max_targets is None:
            #    if "max_targets" in action_dict[keyword]:
            #        max_targets = action_dict[keyword]["max_targets"]
            #    else:
            #        max_targets = 0
            self.action_keywords_dict[keyword] = {"max_targets" : max_targets}
        else:
            sys.exit("Internal Error: mafiaFactionClass calling addAction twice for same keyword: " + keyword)

        #if act_slots:
        #    self.action_keywords_dict[keyword]["act_slots"] = [slot for slot in act_slots]
        #else:
        # This is different than the usual since we know all Mafia general actions have their own action slot
        self.action_slots.append([1])
        self.action_keywords_dict[keyword]["act_slots"] = [self.action_slots[-1]]


    def playerQueueAction(self, keyword):
        for act_slot in self.action_keywords_dict[keyword]["act_slots"]:
            if act_slot[0]:
                act_slot[0] -= 1
            else:
                sys.exit("Error, attempted overqueueing of actions for mafiaFactionClass.")

    def setActionRegex(self):
        self.all_actions_regex = r"not acting"
        for keyword in self.action_keywords_dict:
            self.all_actions_regex = self.all_actions_regex + r"|" + keyword

# *** need to make night immune class, need to make vest class? idk
class RMClass (player):
    def __init__(self, player_name, player_num, role_name, night_num = 0, perpetuated_element = None):
        super().__init__(player_name, player_num, role_name, night_num, perpetuated_element)

        if not perpetuated_element:
            self.perpetuated["shield"] = 1

        elif night_num <= 2:
            self.perpetuated["shield"] = perpetuated_element["shield"]
            if self.perpetuated["shield"]:
                self.innate_defense |= innate_defense_dict["shield"]

        elif night_num == 3:
            del self.perpetuated["shield"]

    def useShield(self):
        self.innate_defense -= innate_defense_dict["shield"]
        self.perpetuated["shield"] = 0

class consigClass (RMClass):
    def act(self, action_obj):
        if action_obj.action == "investigating":
            action_obj.action = "exact_investigating"
        return 1

class courierClass (RMClass):
    def act(self, action_obj):
        if action_obj.action == "transporting":
            charge_used = 0 # ig technically you can transport two of Mafia's kill targets. idk why you would. but this allows that. yay
            for target in action_obj.targets:
                if target.player_num in self.mafia_obj.mafia_kill_targets:
                    if self.perpetuated["kill-transport"]:
                        charge_used = 1
                        self.perpetuated["kill-transport"] = 0
                    else:
                        sys.exit("Error, " + self.player_name + " tried to transport Mafia kill target when no charge was available.")

            if charge_used:
                self.perpetuated["kill-transport"] = 0

        return 1

class janitorClass (RMClass):
    def __init__(self, player_name, player_num, role_name, night_num = 0, perpetuated_element = None):
        super().__init__(player_name, player_num, role_name, night_num, perpetuated_element)
        if (self.perpetuated["cleans"] > 0):
            self.addAction("cleaning")

    def act(self, action_obj):
        if action_obj.action == "cleaning":
            self.perpetuated["cleans"] -= 1
            self.perpetuated["cleans_on"].add(action_obj.targets[0].player_num)

class mafiosoClass (RMClass):
    def __init__(self, player_name, player_num, role_name, night_num = 0, perpetuated_element = None):
        super().__init__(player_name, player_num, role_name, night_num, perpetuated_element)
        if(self.perpetuated["shot"]):
            self.addAction("killing")

    def act(self, action_obj):
        if action_obj.action == "mafioso_killing":
            self.perpetuated["shot"] = 0

class craigClass (RMClass): # I am contractually obligated to specify that Craig means Shapeshifter.
    def __init__(self, player_name, player_num, role_name, night_num = 0, perpetuated_element = None):
        super().__init__(player_name, player_num, role_name, night_num, perpetuated_element)

        if not ((night_num - 1) % 3):
            self.perpetuated["action"] = 1

        self.addAction("acting for")

        if (self.perpetuated["action"]):
            self.addAction("blackmailing")
            self.addAction("blocking")
            self.addAction("cleaning")
            self.addAction("disguising")
            self.addAction("investigating")
            self.addAction("stalking")
            self.addAction("transporting")

    def act(self, action_obj):
        # check if action is acting for, drinking potion, or general_killing
        # *** probably more reliable way to do this
        if not re.match(r"a|dr|g", action_obj.action): 
            if hasattr(action_obj, "ally"):
                action_obj.player = action_obj.ally
                action_obj.player.act(action_obj)
           
            else:
                if re.match("t", action_obj.action):
                    for target in action_obj.targets:
                        if target.player_num in self.mafia_obj.mafia_kill_targets:
                            sys.exit("Error: Shapeshifter " + self.player_name + " attempting to transport Mafia kill target (" + target.player_name + ")")
                 # *** The one case where this gets tricky is if transporting and gets cancelled by Witch control
                self.perpetuated["action"] = 0

        return 1
    
#class nightImmuneClass (player):
#    def __init__(self, player_name, player_num, role_name, night_num = 0, perpetuated_element = None):
#        super().__init__(player_name, player_num, role_name, night_num, perpetuated_element)

#        self.innate_defense |= (innate_defense_dict["night_immune"])

class werewolfClass (player): 
    def __init__(self, player_name, player_num, role_name, night_num = 0, perpetuated_element = None):
        super().__init__(player_name, player_num, role_name, night_num, perpetuated_element)
        if night_num == 1 or night_num == 3:
            self.addAction("stalking")
        else:
            self.addAction("mauling")

        self.innate_defense |=  innate_defense_dict["maul_immune"]

class NENCShieldClass (player):
    def __init__(self, player_name, player_num, role_name, night_num = 0, perpetuated_element = None):
        super().__init__(player_name, player_num, role_name, night_num, perpetuated_element)

        if self.perpetuated["shield"]:
            self.innate_defense |= innate_defense_dict["shield"]

    def useShield(self):
        self.innate_defense -= innate_defense_dict["shield"]
        self.perpetuated["shield"] = 0

necro_actions_dict = {
    "Investigator" : ["category_investigating"],
    "Medium" : ["disguising"],
    "Retributionist" : ["disguising"],
    "Bodyguard" : ["protecting", "vesting"],
    "Medic" : ["alerting"],
    "Trapper" :  ["alerting"],
    "Veteran"  : ["alerting"],
    "Vigilante"  : ["alerting"],
    "Mafioso"  : ["investigating", "exact_investigating"],
    "Ritualist" : ["investigating", "exact_investigating"],
    "Shapeshifter" : ["investigating", "exact_investigating"],
    "Necromancer"  : ["investigating"],
    "Serial Killer ": ["cleaning"],
    "Werewolf" : ["stalking"],
    "Amnesiac" : ["transporting"],
    "Doomsayer" : ["transporting"],
    "Jester" : ["transporting"],
    "Janitor" : ["cleaning"] # ***
}

class necroClass (NENCShieldClass):
    def __init__(self, player_name, player_num, role_name, night_num = 0, perpetuated_element = None):
        super().__init__(player_name, player_num, role_name, night_num, perpetuated_element)
        self.action_to_role_map = {}
        self.base_actions_only = 0

        self.action_slots[0] = [2]
        self.action_slots.append([1])
        super().addAction("hexing", [self.action_slots[0], self.action_slots[-1]])
        
        if self.perpetuated["dead_roles"]:
            for dead_role in self.perpetuated["dead_roles"]:
                self.addAction(dead_role)   

        else:
            self.action_slots.append([1])
            super().addAction("exact_investigating", [self.action_slots[0], self.action_slots[-1]])
            super().addAction("investigating", [self.action_slots[0], self.action_slots[-1]])
            self.base_actions_only = 1

    def addAction(self, dead_role):
        if dead_role in necro_actions_dict:
            options_source = necro_actions_dict[dead_role]

        else:
            options_source = role_class_dict[dead_role]["actions"] # *** needs tested
        
        for opt in options_source:
            # *** number of targets needs to be fixed for variable stuff
            super().addAction(opt)
            if opt in self.action_to_role_map:
                self.action_to_role_map[opt].add(dead_role)
            else:
                self.action_to_role_map[opt] = {dead_role}

    def act(self, action_obj):
        if self.base_actions_only:
            if action_obj.action == "investigating":
                action_obj.action = "exact_investigating"

        elif action_obj.action in self.action_to_role_map:
            if action_obj.action == "investigating" and "exact_investigating" in self.action_to_role_map: # automatically "upgrade" to exact investigating if it's available when ambiguous "investigating" is used
                action_obj.action = "exact_investigating"

            role_used = next(iter(self.action_to_role_map[action_obj.action]))

            self.perpetuated["dead_roles"][role_used] -= 1
            if not self.perpetuated["dead_roles"][role_used]:
                self.perpetuated["dead_roles"].pop(role_used, None)

                if role_used in necro_actions_dict:
                    options_source = necro_actions_dict[role_used]
                else:
                    options_source = role_class_dict[role_used]["actions"]

                for opt in options_source:
                    self.action_to_role_map[opt].remove(role_used)
                    if not self.action_to_role_map[opt]:
                        del self.action_to_role_map[opt]

                match action_obj.action:
                    # *** maybe pull off defaults idk
                    case "delivering":
                        if not self.perpetuated["delivered_potions"]:
                            self.perpetuated["delivered_potions"] = {}
                    # this is checked in the action itself
                    #case "disguising":
                    #    if not self.perpetuated["active_disguise"]:
                    #        self.perpetuated["active_disguise"] = [-1, -1]
                    case "dousing":
                        if not self.perpetuated["douses"]:
                            self.perpetuated["douses"] = []

        elif action_obj.action != "hexing":
            sys.exit("Error, " + action_obj.action + " attempted by Necromancer " + self.player_name + " when unavailable.")   

    def getDeathInfo(self, player, is_vote = 0):
        if startsWVowel(player.role_name):
            result = "an"
        else:
            result = "a"
        result = player.player_name + " was " + result + " " + player.role_name + "! "
        #result += "You may now " # *** I'm lazy rn, might implement later
        self.notifications.append(result)
        if player.role_name in self.perpetuated["dead_roles"]:
            self.perpetuated["dead_roles"][player.role_name] += 1
        else:
            self.perpetuated["dead_roles"][player.role_name] = 1
        
        if is_vote:
            self.addAction(player.role_name)

class amneClass (player):
    def __init__(self, player_name, player_num, role_name, night_num = 0, perpetuated_element = None):
        super().__init__(player_name, player_num, role_name, night_num, perpetuated_element)

    def getDeathInfo(self, player, is_vote = 0):
        if player.faction > faction_dict["Town"]:
            self.notifications.append(player.player_name + " was not a member of the Town!")
        else:
            self.notifications.append(player.player_name + " was a member of the Town!")
            # *** stuff here for remember updates
            # *** including shield update

class doomClass (player):
    def __init__(self, player_name, player_num, role_name, night_num = 0, perpetuated_element = None):
        super().__init__(player_name, player_num, role_name, night_num, perpetuated_element)

        if night_num == 1:
            self.addAction("checking")

        else:
            self.addAction("dooming")

    # *** is act f'n necessary?

player_class_map = {
            "Priest" : priestClass,
            "Alchemist" : alchClass,             
            "Bodyguard" : bodyguardClass,
            "Cleric" : clericClass,
            "Doctor" : docClass,
            "Medic" : medicClass,
            "Trapper" : trapperClass,
            "Veteran" : veteranClass,
            "Vigilante" : vigiClass,
            "Blackmailer" : RMClass,
            "Consigliere" : consigClass,
            "Consort" : RMClass,
            "Courier" : courierClass,
            "Disguiser" : RMClass,
            "Janitor" : janitorClass,
            "Mafioso" : mafiosoClass,
            "Ritualist" : RMClass,
            "Shapeshifter" : craigClass,
            "Stalker" : RMClass,
            "Werewolf" : werewolfClass,
            "Lifebinder" : NENCShieldClass,
            "Necromancer" : necroClass,
            "Witch" : NENCShieldClass,
            "Amnesiac" : amneClass,
            "Doomsayer" : doomClass
        }