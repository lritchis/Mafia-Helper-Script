import re
import sys
from pathlib import Path
import json
import xml.etree.ElementTree as ET
import bisect
import random as r
from player_classes import *
from global_def import *

# *** all the support code for reading/writing that is done in the other files should be placed as a f'n in this file instead
class game:
    def __init__(self, data_file, action_file = None, vote_target = None):
        self.json_data = {"role_slots" : {},
                          "players" : {}}
        if action_file is None: # init case (no action file)
             self.parseInitFile(data_file)
        
        else: # night evaluation case
            self.parseStatusFile(data_file,vote_target)
            self.parseActionFile(action_file)
            # *** evaluate actions f'n
            self.evaluateActions()

    def parseInitFile(self, init_file):
        file = open(init_file, 'r')
        #self.filename = Path(setup_file).name 
        self.filename = re.sub(r"\.txt","",Path(init_file).name)
        self.filename = re.sub(r"\s","_",self.filename,)
        self.players = []
        self.categories = {}
        player_num = 0
        while (True):
            current_line = file.readline() ## read next line in setup file
            if not current_line: ## break loop when file ends
                file.close()
                break

            # search for valid categories in current_line
            slot_search = re.search(category_regex, current_line)

            # verify that a valid slot has been identified
            if slot_search:
                slot_name = slot_search.group()

                # remove category from current_line string
                current_line = re.sub(category_regex+r'\s',"",current_line)

                # search for valid role in current line
                role_search = re.search(roles_regex, current_line)
                if not role_search:
                    sys.exit("Error, invalid role found: " + current_line)
                
                role_name = role_search.group()
                # remove role from current_line string
                current_line = re.sub(roles_regex,"",current_line)
                # the whitespace wouldn't play nice, had to remove it separately
                current_line = re.sub(r'\A\s',"",current_line)
                # remove newline character and assign to player_name
                player_name = re.sub(r'\n',"",current_line)

                # ***
                #if role_name == "Executioner":
                #    target_name = re.match(r'\(target\s([A-Za-z]+)\)',player_name).group()[0] # ***
                #    player_name = re.sub(r'\(target\s([A-Za-z]+)\)',"",player_name)

                player_obj = player_class_map.get(role_name, player)(player_name, player_num, role_name)
                self.players.append(player_obj)
                player_num = player_num + 1
                self.categories[slot_name] = role_name
            # if text input does not contain a valid role category, exit with error
            else:
                sys.exit("Error, no valid role category detected in: " + current_line) 
    
    def parseStatusFile(self, status_file,vote_target = None):
        self.categories = {}

        self.players = []
        self.notify_for_deaths = set() # set to hold Amnesiacs and Necromancers that learn information for every death
        # will add 1 for every Townie found. Compared to a logical condition for finding the last Townie this is easier and should be just as efficient
        self.players_dict = {}
        self.players_regex = "Mafia"
        mafia_dict = {}
        self.mafia_obj = None
        self.action_queue = []
        
        self.num_town = 0
        self.living_medium = 0
        self.num_living = 0
        self.town_death = 0 

        # *** Add parsing for dead players that can act (Medium seance, Jester haunt)

        with open(status_file, "r") as status_file:
            data = json.load(status_file)

        self.filename = data["filename"]
        self.night_num = data["night"] + 1

        self.scheduled_actions = data["scheduled_actions"]

        for role_slot in data["role_slots"]:
            self.categories[role_slot] = data["role_slots"][role_slot]

            # Validate role
            role_search = re.search(roles_regex, self.categories[role_slot])
            if not role_search:
                sys.exit("Error, invalid role found: " + self.categories[role_slot])

        for player_name in data["players"]:
            role_name = data["players"][player_name]["role"]
            perpetuated = data["players"][player_name]["perpetuated"]
            player_num = data["players"][player_name]["player_num"]
             # *** check if default is running? I think it is
            player_obj = player_class_map.get(role_name, player)(player_name, player_num, role_name, self.night_num, perpetuated)
            self.players_dict[player_name] = player_obj

            # *** What was this meant to be used for?
            if (role_class_dict[role_name]["faction"] == "Town"):
                self.num_town += 1

            if(player_obj.perpetuated["living_status"] == 1):
                self.players_regex = self.players_regex + r"|" + player_name

                if player_obj.faction == faction_dict["Mafia"]:
                    mafia_dict[player_obj.player_name] = player_obj

                self.num_living += 1  
                
                if((role_name == 'Medium')):
                    self.living_medium = 1

            if (role_name == "Necromancer") or (role_name == "Amnesiac"):
                self.notify_for_deaths.add(player_obj)

            self.players.append(player_obj)

        if vote_target:
            vote_target = self.targetText2PlayerNum(vote_target)
            for notified_player in self.notify_for_deaths: 
                notified_player.getDeathInfo(self.players[vote_target], is_vote=1) # *** kinda brute force, hopefully change when making day phase script
            self.players[vote_target].perpetuated["living_status"] = 0
            self.num_living -= 1
        
        # initialize Mafia class object if any members of the Mafia are alive
        if mafia_dict:
            self.mafia_obj = mafiaFactionClass(mafia_dict, self.night_num, self.num_living > int(len(self.players) / 2))
    
    def parseActionFile(self, action_file):
        file = open(action_file, 'r')
        #self.night_num =  
        #self.night_num = re.sub(r"\n","",self.night_num)
        # *** Might remove
        file.readline() # the first line of the action file should be the night number
        # should I verify this? Yes. Will I? No
        while (True):
            current_line = file.readline() # read next line
            if not current_line: # break loop when file ends
                file.close()
                break
            player_name = re.search(self.players_regex,current_line)
            if player_name:
                player_name = player_name.group()
                if re.match(r"\A(\d+\.\s+){0,1}" + player_name, current_line):
                    action_text = re.sub(r"\A(\d+\.\s+){0,1}" + player_name, "", current_line)
                    if player_name in self.players_dict: # *** can be cleaned up I think
                        player_num = self.players_dict[player_name].player_num
                        self.queueActions(self.players[player_num], action_text)
                    elif player_name == "Mafia":
                        self.queueActions(self.mafia_obj, action_text) ### TEST *** need to update with test stuff!!!
                else:
                    print("Warning, cannot evaluate action due to incorrect format. Ignoring line: " + current_line)
            #print(player_name)

    def queueActions(self, player, action_text): # this function parses action_text for actions that are possible given the input player,
    # creates an actionObject for each, and then adds that actionObject to game.action_queue
        action_text = re.sub(r"\n","",action_text) # remove any newline characters from action_text

        if player.all_actions_regex is None:
            player.setActionRegex()

        while(action_text != ""):
            action_found = re.search(r"\A\s{0,1}(" + player.all_actions_regex + r")(\s|$)?",action_text) #***
            if action_found:
                action_text = re.sub(action_found.group(), "", action_text,count=1) # remove found action from text
                current_action = action_found.group(1)
                if re.match("not acting", current_action):
                    break
                player.playerQueueAction(current_action)

                max_targets = player.action_keywords_dict[current_action]["max_targets"]
                if(re.search(r"\s(" + player.all_actions_regex + r")\s{0,1}",action_text)): # there is at least one more action
                    # *** NOTE this does not work for actions attempted that aren't in the keywords, if it is alongside 
                    # a valid action. Not pressing but should be fixed. 
                    # I think can be fixed by creating a player list regex? idk
                    targetting_text = re.sub(r",\s(" + player.all_actions_regex + r").*", "", action_text) # remove the next action and everything after
                    action_text = re.sub(r"\A" + targetting_text + ",","",action_text)
                else:
                    targetting_text = action_text
                    action_text = re.sub(r"\A" + targetting_text,"",action_text) # remove targetting_text from action_text

                # determine targets
                targets = []
                # *** taking multiple actions does not work, need to fix
                num_commas = len(re.findall(",",targetting_text))
                if(targetting_text): # *** might want to make this max_targets. should test
                    if (num_commas > 0): # 3 or more targets
                        for target_num in range(num_commas + 1): # *** This needs to be improved, names are very limited rn
                            targets.append(re.search(r"\A[a-zA-Z0-9]+(\s[A-Z])?",targetting_text).group())
                            if(target_num <= num_commas):
                                targetting_text = re.sub(r"\A[a-zA-Z0-9]+(\s[A-Z])?,\s","",targetting_text)
                    elif (re.search(r"\sand\s", targetting_text)): # two targets
                        targets.append(re.search(r"\A[a-zA-Z0-9]+(\s[A-Z])?",targetting_text).group())
                        targetting_text = re.sub(r"\A[a-zA-Z0-9]+(\s[A-Z])?\sand\s","",targetting_text)
                        targets.append(re.search(r"\A[a-zA-Z0-9]+(\s[A-Z])?",targetting_text).group())
                    else: # single target
                        targets.append(targetting_text)
                    if(len(targets) > max_targets):
                        sys.exit("Too many targets selected for " + player.player_name + " (" + current_action + "), maximum of " + str(max_targets) + " target(s).")
                player.actions.append(actionObject(current_action, player, targets))
                self.action_queue.append(player.actions[-1]) # queue action

            else:
                sys.exit("No valid option found in: " + action_text)

    def evaluateActions(self): 
        action_eval_map = {
            "arming" : self.resolveArm,
            "acting for" : self.queueActingFor,
            "activating" : self.queueActivate,
            "drinking potion" : self.queueDrinkingPotion,
            "igniting" : self.resolveIgnite,
            "reviving" : self.resolveRevive,
            "jailing" : self.resolveJail,
            "alerting" : self.setActionAttribute,
            "transporting" : self.queueResolution,
            "resolve_transporting" : self.resolveTransports,
            "hallowing" : self.applyHallowed,
            "controlling" : self.resolveControl,
            "blocking" : self.resolveBlock,
            "disguising" : self.queueResolution,
            "resolve_disguising" : self.resolveDisguises,
            "trapping" : self.resolveTrap,
            "dousing" : self.resolveDouse,
            "blackmailing" : self.resolveBlackmail,
            "investigating" : self.resolveInvestigate,
            "category_investigating" : self.resolveInvestigate,
            "exact_investigating" : self.resolveInvestigate,
            "checking" : self.resolveCheck,
            "binding" : self.queueResolution,
            "shooting" : self.queueShooting,
            "general_killing" : self.queueResolution,
            "mafioso_killing" : self.queueResolution,
            "cleaning" : self.resolveClean,
            "mauling" : self.queueResolution,
            "stabbing" : self.queueResolution,
            "delivering to" : self.resolveDeliver,
            "protecting" : self.queueResolution,
            "saving" : self.queueResolution,
            "self-saving" : self.queueSelfSave,
            "blessing" : self.queueBless,
            "vesting" : self.resolveVest,
            "resolve_attacking" : self.resolveAttacks,
            "hexing" : self.queueResolution,
            "resolve_hexing" : self.resolveHexes,
            "resolve_death_delivering" : self.resolveDeathDelivers,
            "resolve_binding" : self.resolveBinds,
            "watching" : self.queueResolution,
            "tracking" : self.queueResolution,
            "stalking" : self.queueResolution,
            "resolve_observing" : self.resolveObserve,
            "resolve_hallowing" : self.resolveHallows,
            "dying from guilt" : self.resolveGuilt,
            "wiretapping" : self.resolveWiretap
        }

        self.active_defense_res_dict = {
                    "saving" : self.resolveSave,
                    "activating" : self.resolveActivate,
                    "drinking potion" : self.resolveDrinkingPotion,
                    "self-saving" : self.resolveSelfSave,
                    "blessing" : self.resolveBless
                }
        
        self.innate_defense_res_dict = { # I could put this in global_def.py but since active_defense_res_dict needs to be here, it's fine
            innate_defense_dict["shield"] : "Someone tried to attack you but they broke your shield instead!",
            innate_defense_dict["night_immune"] : "Someone tried to attack you but you are immune!",
            innate_defense_dict["maul_immune"] : "Someone tried to attack you but you are immune!",
            innate_defense_dict["vest"] : "Someone tried to attack you but you were vested!"
        } 

        #self.public_announcements = []
        self.death_announcements = {}
        self.narrator_announcements = []
        self.indeterminant = []

        # *** I think targetting is screwed up because of the player_locations list now being a copy. That should just be made a list with player nums
        # action queue pre-processing
        #if any(action_obj.action == 'disguising' for action_obj in self.action_queue):
        #    self.action_queue.append(actionObject('determineAppearances', action_dict['disguising']['priority'] + .1, 0))
        
        # *** This is a temp fix and resolution stuff needs to be cleaned up
        self.resolution_dict = {}

        # queue any scheduled actions and reset game.scheduled_actions so new entries can be collected
        if self.scheduled_actions:
            for player_num in self.scheduled_actions:
                for action in self.scheduled_actions[player_num]:
                    self.action_queue.append(actionObject(action, targets=[int(player_num)])) # note player_num here is stored as a string in the JSON
            self.scheduled_actions = {}

        if self.mafia_obj:
            if not ((self.mafia_obj.actions) and self.mafia_obj.actions[0].action == "arming"): # *** change this to dict blah blah
                sys.exit("Error, Mafia must arm a member.")

        self.action_queue.sort(key = lambda x: x.priority) # sort action queue by priority
        self.player_locations = [player.player_num for player in self.players] # list that holds player_num and is shifted by Transporters

        # *** entire section with how Vet and Trapper are resolved does not properly account for transports, blocks, controls, etc.
        for action_obj in self.action_queue:
            if action_obj.targeted:
                for i in range(len(action_obj.targets)):
                    action_obj.targets[i] = self.targetText2PlayerNum(action_obj.targets[i])
                    #target_inds.append(self.targetText2PlayerNum(action_obj.targets[i])) 
                    #if (isinstance(action_obj.targets[i],str)): # for blocks I've done some replacing of the targets with their index numbers already. 
                        # *** Instead of this, I should just do all of this ahead of time in the same place, probably. Are there issues with that?

        while(self.action_queue): 
            action_obj = self.action_queue[0]
            target_inds = []

            if not (action_obj.cancelled):
                if action_obj.targeted: 
                    if action_obj.is_visit:
                        action_obj.cancelled = self.processVisit(action_obj)
                    # *** else statement might go here to do targeted non-visits. Right now that would hurt some Arso functionality so I'll decided later

                # *** PLAN: Transports, controls, blocks, hallows, and traps will be set as non-visits and then visits assigned manually in
                # resolution f'n
                # *** need to implement immunities
                if not (action_obj.cancelled): # checking this again feels kinda gross but idk how to do that more cleanly 
                    # resolve any role-specific resource tracking or limitations # *** could word this comment better later
                    if(getattr(action_obj.player, "act", 0)): # *** this is technically not checking if this is a f'n
                        action_obj.player.act(action_obj)

                    # action_eval_map mapped to f'n to resolve particular action. Default value is 0 # *** could do some manner of error checking here but not gonna for now
                    action_eval_map.get(action_obj.action, self.nullResolution)(action_obj)
                        
            self.action_queue.pop(0)

    def processVisit(self, action_obj):
        # *** Trap and hallow still need to be integrated into f'n to process transports and cancels
        #action_obj.targets_player_num = action_obj.targets.copy # *** this is used in Doc to track self-save. Shouldn't be needed. Remove. # *** Just commented out for now, in case
        for i in range(len(action_obj.targets)):
            action_obj.targets[i] = self.getTargetPlayer(action_obj.targets[i])
            action_obj.targets[i].visitors.append(action_obj.player) 

        for target in action_obj.targets:
            if getattr(target, "alerting", 0): # *** this needs to be tested
                # *** I think this has issues cancelling multi-target actions # I doh't think this should be an issue anymore but not tested
                # an alerting player can never be transported, so using self.players list directly
                self.queueResolution(actionObject("alerting", target, [action_obj.player]))
                action_obj.cancelled = 1
                return 1
             
        if (action_obj.player.faction >= faction_dict["non-Town"]):
            for target in action_obj.targets:
                if (target.trappers_targeting):
                    for trapper in target.trappers_targeting:
                        trapper.perpetuated["traps_landed"] = set(trapper.perpetuated["traps_landed"])

                        if(action_obj.player.player_num in trapper.perpetuated["traps_landed"]):
                            trapper.perpetuated["traps_landed"].remove(action_obj.player.player_num)
                            trapper.perpetuated["num_traps"] = 1
                            self.queueResolution(actionObject("trapping_atk", trapper, [action_obj.player]))
                            trapper.notifications.append("Your trap on " + target.player_name + " attacked someone!") # *** need to sort out, probably
                                # *** Need to cancel action (not implemented properly) # idk if this is still true
                            action_obj.cancelled = 1
                            return 1
                        
                        else:
                            trapper.perpetuated["traps_landed"].add(action_obj.player.player_num)
                            action_obj.player.notifications.append("You were trapped!")
                            trapper.notifications.append("Your trap on " + target.player_name + " was activated!") # *** re-write so only one noti
            
        # *** this whole f'n needs work, but everything below here hasn't even been considered
            # *** note hallow not currently cancelling the visit
            if "hallow_cancels" in action_dict[action_obj.action]:
                for target in action_obj.targets:
                    if getattr(target, "hallowed_by", 0):
                        action_obj.player.notifications.append("Your " + action_obj.action + " was blocked by a Priest's hallow!")
                        action_obj.cancelled = 1

                        for hallower in target.hallowed_by:
                            hallower.successful_hallow = 1

                if action_obj.cancelled:
                    for target in action_obj.targets:
                        target.visitors.remove(action_obj.player)
                    return 1

        return 0

    def nullResolution(self, action_obj):
        print("No f'n associated with action: " + action_obj.action) # *** for testing, probably remove

        return 0

    def resolveGuilt(self, action_obj):
        self.killPlayer(action_obj.targets[0], action_obj)

    def resolveObserve(self, obs_action):
        night_visits = {}
        determined_night_visits = {} # I believe this could be made more memory efficient by not using 
        # determined_night_visits and removing from night_visits once a determination has been made
        # idk about speed efficiency. also idc that much probably
        obs_dict =  self.resolution_dict[obs_action.action]

        for action_type in obs_dict:
            for action_obj in obs_dict[action_type]:
                if ((action_obj.priority == action_dict["watching"]["priority"])  # Lookout stuff
                    | (action_obj.priority == action_dict["stalking"]["priority"])):
                    visitors = action_obj.targets[0].visitors.copy()
                    visitors.remove(self.players[action_obj.player.player_num]) # remove person acting from visit list

                    num_visitors = len(visitors)
                    if num_visitors == 0:
                        result = "wasn't visited by anyone" # *** need to check this phrasing
                    elif num_visitors == 1:
                        result = "was visited by " + self.getPlayerAppearance(visitors[0], "name")
                    else:
                        result = "was visited by"
                        for visitor_ind in range(num_visitors):
                            if visitor_ind == (num_visitors - 1):
                                result = result + " and " + self.getPlayerAppearance(visitors[visitor_ind], "name")
                            else:
                                result = result + " " + self.getPlayerAppearance(visitors[visitor_ind], "name") 
                                if num_visitors > 2:
                                    result = result + ","
                    
                    result = "Your target " + result + "!"
                    action_obj.player.notifications.append(result)

                if ((action_obj.priority == action_dict["tracking"]["priority"]) # tracker stuff
                    | (action_obj.priority == action_dict["stalking"]["priority"])): 
                    if not (night_visits):
                        # construct dict of all night visits with the visitor's player_num as the key and the 
                        # visited players' player_num in a list as the value
                        # *** I could start buidling this in the Lookout results to save time ig? idk. not pressing
                        for player in self.players:
                            for visitor in player.visitors:
                                night_visits.setdefault(visitor.player_num, []).append(player.player_num)  
                        all_visits = [visit for visitor in list(night_visits.values()) for visit in visitor]

                        # this section can be un-commented to debug the list of all visits for the night
                        #all_visitors = []
                        #for visitor in night_visits.keys():
                        #    for num_visits in range(len(night_visits[visitor])):
                        #        all_visitors.append(visitor)
                        #print(all_visitors)
                        #for visit_ind, visitor in enumerate(all_visitors):
                            #print(self.players[visitor].player_name + " to " + self.players[all_visits[visit_ind]].player_name)

                    tracked_target = self.getPlayerAppearance(action_obj.targets[0]) # disguises swap who is effectively being tracked
                    
                    # obtain "result" where result is the player_num of the player that the target is tracked to
                    if(tracked_target.player_num in determined_night_visits):
                        result = determined_night_visits[tracked_target.player_num]

                    else:
                        if (tracked_target.player_num in night_visits): # case where the apparent target did make a visit
                            if (len(night_visits[tracked_target.player_num]) == 1):
                                result = night_visits[tracked_target.player_num][0]
                            
                            else: # (len(night_visits[tracked_target.player_num]) > 1)
                                if getattr(tracked_target, "kill_target", 0): # armed Mafia always tracked to kill
                                    result = tracked_target.kill_target
                                else:
                                    result = r.choice(night_visits[tracked_target.player_num]) # randomly determine which visit the Tracker sees
                                
                                determined_night_visits[tracked_target.player_num] = result # once a target has been randomly determined, any
                                # tracks should return the same result

                                # *** can implement functionality for evil players choosing their tracked target here
                                indet_string = ("Random Tracker results for " + action_obj.player.player_name
                                    + " tracking " + action_obj.targets[0].player_name 
                                    + ", " + self.players[result].player_name 
                                    + " chosen. (Options: " + self.players[result].player_name
                                )
                                
                                for visit in night_visits[tracked_target.player_num]:
                                    if visit != result:
                                        indet_string += ", " + self.players[visit].player_name
                                indet_string += ")"
                                self.indeterminant.append(indet_string) # tell Narrator that an indeterminancy occured
                        
                        else: # if the apparent target did not visit, pull randomly from all the night's visits
                            result = r.choice(all_visits)
                            determined_night_visits[tracked_target.player_num] = result
                            
                            indet_string = ("Random Tracker results for " + action_obj.player.player_name
                                    + " tracking " + action_obj.targets[0].player_name 
                                    + ", " + self.players[result].player_name 
                                    + " chosen from list of all visits tonight. (" + str(len(all_visits)) + " total)"
                                    )
                            self.indeterminant.append(indet_string)

                    action_obj.player.notifications.append("Your target visited " + self.players[result].player_name + "!")
                    if(action_obj.targets[0].faction >= faction_dict["Mafia"]):
                        action_obj.targets[0].notifications.append("You were tracked! They saw you visit "
                            + self.players[result].player_name + ".")
        return 1  

    def killPlayer(self, player_num, death_source):
        if death_source.action in death_message_dict:
            self.num_living -= 1

            dying_player = self.players[player_num]
            dying_player.perpetuated["living_status"] = 0

            # sacrificing and dying from guilt don't include 'were'
            if re.match(r"sa|dy", death_source.action):
                dying_player.notifications.append("You " + death_message_dict[death_source.action] + "!")
            else:
                dying_player.notifications.append("You were " + death_message_dict[death_source.action] + "!")

            if(player_num not in self.death_announcements):
                self.death_announcements[player_num] = [death_source.action]
            else:
                self.death_announcements[player_num].append(death_source.action)

            for notified_player in self.notify_for_deaths: # *** we could integrate kills into action queue and queue this notification for Amnes/Necros, idk. should consider
                notified_player.getDeathInfo(self.players[player_num])

            if "cleaned_by" in dying_player.perpetuated:
                dying_player.notifications.append("You were cleaned!")
                for cleaner_num in dying_player.perpetuated["cleaned_by"]:
                    clean_str = getRoleDescriptor(dying_player.role_name)
                    clean_str = dying_player.player_name + " was " + clean_str + "!"
                    self.players[cleaner_num].notifications.append(clean_str)

            if dying_player.faction == faction_dict["Town"]:
                self.town_death = 1 # used to track activation of Necro hex

            if "delivered_potions" in dying_player.perpetuated:
                targets = [int(target_num) for target_num in dying_player.perpetuated["delivered_potions"] if target_num != dying_player.player_num]
                self.queueResolution(actionObject("death_delivering", player = dying_player, targets = targets))
                #del dying_player.perpetuated["delivered_potions"] #***

        else:
            sys.exit("Death source not recognized: " + death_source.action)

    # *** should consider the order I want announcements to be made in
    def writeNotifications(self, notifications_file):
        notifications_file.write("Night " + str(self.night_num) + ":\n")
        for dead_player_num in self.death_announcements:
            dead_player = self.getTargetPlayerAbs(dead_player_num)
            noti = dead_player.player_name + " died last night. "
            for death_source in self.death_announcements[dead_player_num]:
                # sacrificing and dying from guilt don't include 'was'
                if re.match(r"sa|dy", death_source):
                    noti += "He/She " + death_message_dict[death_source] + ". "
                else:
                    noti += "He/She was " + death_message_dict[death_source] + ". "
            
            # *** can modify this text to include "the" for unique roles. If I'm not lazy
            noti += "He/She was "
            if "cleaned_by" in dead_player.perpetuated:
                noti += "cleaned."

                del dead_player.perpetuated["cleaned_by"] # done here so we can still tell they were cleaned. 
                # *** means I'll have to remember to do this in the day version too.
            else:
                self.players[dead_player_num].notifications.append("Will?") # this is not writing out to the file, but prevents having repeat "Will?" messages

                appearance = self.getPlayerAppearance(dead_player,"role")
                # *** needs to be updated to use "the" for unique roles
                noti += getRoleDescriptor(appearance) + "."

            notifications_file.write(noti + "\n")

        for announcement in self.narrator_announcements:
            notifications_file.write(announcement + "\n")
        
        notifications_file.write("__________________\n")

        for player_num, player in enumerate(self.players):
            notifications_file.write(str(player_num + 1) + ". " + player.player_name + "\n")              
            for noti in player.notifications:
                notifications_file.write(noti + "\n")

        notifications_file.write("__________________\n")
        notifications_file.write("Indeterminancies:\n")
        for indet in self.indeterminant:
            notifications_file.write(indet + "\n")

    ## Helper Functions for Game Class
    def queueResolution(self, action_obj):
        if action_obj.action in res_name_map:
            res_action = "resolve_" + res_name_map[action_obj.action]
        else:
            res_action = "resolve_" + action_obj.action

        if res_action not in self.resolution_dict:
            self.resolution_dict[res_action] = {}

            # *** This just seems poorly executed. idk how to do it better, though. While loop maybe?
            if res_action in action_dict:
                queue_len = len(self.action_queue)
                end_of_queue = 1
                if queue_len > 1:
                    for queue_ind, remaining_action in enumerate(self.action_queue[1:]):
                        if remaining_action.priority > action_dict[res_action]["priority"]:
                            end_of_queue = 0
                            break
                    queue_ind += end_of_queue + 1 # end_of_queue is 1 when we're placing at res at end of action. +1 for starting offset in for loop
                else:
                    queue_ind = 1
                self.action_queue.insert(queue_ind, actionObject(res_action))

        if action_obj.action in self.resolution_dict[res_action]:
            self.resolution_dict[res_action][action_obj.action].append(action_obj)
        else:
            self.resolution_dict[res_action][action_obj.action] = [action_obj]

        #for target in action_obj.targets:
        #    self.resolution_dict[res_action].setdefault(target.player_num, res_obj_map.get(res_action, resObject)(target.player_num))
        #    self.resolution_dict[res_action][target.player_num].addAction(action_obj)

    # *** the resolution_exists thing is weird
    def findResolutionObj(self, action_obj, resolution_exists = 0): # *** need to go back and use this for BM and such. plus target_inds usage change
        queue_here = 1
        for queue_ind, remaining_action in enumerate(self.action_queue): # *** this needs thorough testing
            if  remaining_action.action == "resolve_" + action_obj.action:
                
                remaining_action.player.append(action_obj)
                resolution_exists = 1
                break
            elif (type(remaining_action.priority) is int):
                if(remaining_action.priority == action_obj.priority):
                    queue_here = queue_ind + 1

        if resolution_exists == 0:
            self.action_queue.insert(queue_here, actionObject("resolve_" + action_obj.action, [action_obj]))
            resolution_exists = 1

        return resolution_exists # should always be 1, but better not to hard code it I suppose

    #def nullResolution(self, action_obj):
    #    return 1

    def setActionAttribute(self, action_obj):
    # catch for actions (alerting, vesting) that just flip an attribute in the player class object
        setattr(action_obj.player, action_obj.action, 1)
        return 1

    # Game Class Helper Functions for Role Actions
    def resolveArm(self, action_obj):
        killing = 0 # *** this will be unecessary later when I'm not being lazy and make actions a dict
        mafia_obj = action_obj.player
        
        for member in mafia_obj.members_dict: # *** this can be much simpler with players_dict but don't feel like doing that overhaul rn
            if mafia_obj.members_dict[member].player_num == action_obj.targets[0]:
                armed_mafia = mafia_obj.members_dict[member]

            if "killing" in mafia_obj.members_dict[member].action_keywords_dict: # *** actually maybe can't simplify if I'm doing this, lol
                for mafia_action in mafia_obj.members_dict[member].actions:
                    if mafia_action.action == "killing":
                        mafia_obj.mafia_kill_targets.add(mafia_action.targets[0])
                        mafia_action.action = "mafioso_killing" # I don't like doing this here, feels weird, but Mafia HAS to arm so this SHOULD always work (trust)
                        # I could do it in Mafioso's .act() f'n but then it stays as just "killing" until then while I change the general here, idk, it's weird

        for queued_action in mafia_obj.actions: # *** I probably wanna make all class action lists into dicts eventually
            if queued_action.action == "killing":
                killing = 1
                queued_action.player = armed_mafia
                mafia_obj.mafia_kill_targets.add(queued_action.targets[0])
                armed_mafia.kill_target = queued_action.targets[0]
                queued_action.action = "general_killing"
                break              
                 
        if killing == 0 and armed_mafia.actions:
            sys.exit("Error: Armed Mafia cannot act if they do not kill. (Armed Mafia: " + armed_mafia.player_name + ")")

        return 1

    def queueActingFor(self, action_obj):
        for ally_action in self.players[action_obj.targets[0]].actions:
            # all of the valid actions Shapeshifter can take for an ally will use only the default action slot
            if ally_action.player.action_keywords_dict[ally_action.action]["act_slots"][0] is ally_action.player.action_slots[0]:
                ally_action.ally = ally_action.player
                ally_action.player = action_obj.player
                return # this assumes there is only one possible valid action. If this becomes untrue then will need to change         

        # I could see this being within the for loop, to only run if an action is actually being taken, but idk I think this is more useful?
        sys.exit("Error: No valid action found in: " + action_obj.player.player_name + " acting for " + self.players[action_obj.targets[0]].player_name)
    
    def resolveWiretap(self, action_obj):
        if self.num_living > (len(self.players)/2):
            for target_num in action_obj.targets:
                self.players[target_num].notifications.append("You were wiretapped!")
        else: # *** if we're getting this, it's because wiretaps were possible when night started and people died so it no longer is. Need a parallel for voting.
            self.narrator_announcements.append("Half of the original players are dead! This means no more wiretaps and role calls are legal.")

        return 1

    def resolveJail(self, action_obj): # *** think about this harder if Jailor is added back
        action_obj.targets[0].jailed = 1
        # sets cannot_execute from 1 to 0 for the next night. Code has already verified against an illegal execution
        # by not adding "executing" to Jailor's action keywords when initialized
        action_obj.player.cannot_execute = 0
        return 1

    def resolveIgnite(self, action_obj): # *** if jail comes back the priority needs fixed
        if(action_obj.targets):
            for douse_ind in action_obj.targets:
                douse_ind = int (douse_ind) - 1
                target_inds.append(action_obj.player.perpetuated["douses"][douse_ind])
        else:
            target_inds = action_obj.player.perpetuated["douses"].copy()

        for target in target_inds:
            action_obj.player.perpetuated["douses"].remove(target)
            self.players[target].perpetuated["doused_by"].remove(action_obj.player.player_num)

            if self.players[target].jailed: # *** could make a dict for phrasing from actions (i.e. igniting to ignite) if desired
                self.players[target].notifications.append("Someone tried to ignite you, but you were in jail!")
            elif (self.players[target].role_name == "Arsonist"):
                self.players[target].notifications.append("Someone tried to ignite you, but you are immune!")
                action_obj.player.notifications.append("You tried to ignite another Arsonist!") # *** idk if that's correct
            else:
                self.killPlayer(target, action_obj)

        return 1

    def resolveRevive(self, action_obj):
        target = self.getTargetPlayerAbs(action_obj.targets[0])
        if target.perpetuated['living_status'] == 1:
            sys.exit("Error, Retributionist cannot revive a living player. (" + 
                        action_obj.player.player_name + " reviving " + target.player_name + ")")
        return 1

    def applyHallowed(self, action_obj):
        if getattr(action_obj.targets[0], "hallowed_by", 0):
            action_obj.targets[0].hallowed_by.add(action_obj.player)
        else:
             action_obj.targets[0].hallowed_by = {action_obj.player}

        self.queueResolution(action_obj)

    def resolveHallows(self, resolution_obj):
        for hallow_action in self.resolution_dict["resolve_hallowing"]["hallowing"]:
            if hasattr(hallow_action.player, "successful_hallow"):
                hallow_action.player.notifications.append("Your hallow prevented an action!")

    def grantTempImmunity(self, action_obj):
        for target in action_obj.targets:
            target.perpetuated["gained_temp_immunities"].add(action_obj.action)
    
    def resolveControl(self, action_obj):
        # *** does not actually implement a control
        # *** need to check against immunities
        

        if action_obj.action in action_obj.targets[0].active_immunities:
            action_obj.player.notifications.append("Your control failed!")
            action_obj.targets[0].notifications.append("Someone tried to control you, but you were immune!")

        else:
            # *** more to be done here with actually re-directing target, looking for if target is controlling, and paradox stuff ofc
            action_obj.targets[0].notifications.append("You were controlled!")
            result = getRoleDescriptor(action_obj.targets[0].role_name)               

            action_obj.player.notifications.append("Your target is " + result + "!")

            self.grantTempImmunity(action_obj)

        return 1
    
    def resolveBlock(self, action_obj):
        target = action_obj.targets[0]

        if action_obj.action in target.active_immunities:
            target.notifications.append("Someone tried to roleblock you, but you were immune!")

        else:
            target.notifications.append("You were roleblocked!")

            for action in target.actions:
                if action.action != "blocking": # *** blah blah more to do here
                    action.cancelled = 1

            self.grantTempImmunity(action_obj)
        #for queue_ind, remaining_action in enumerate(self.action_queue):
        #    if remaining_action.player is target:
        #        remaining_action.cancelled = 1

        return 1

    def resolveTrap(self, action_obj):
        for target in action_obj.targets:
            target.trappers_targeting.append(action_obj.player)
        print("***Trapping/rigging neeeds fully implemented")
        return 1

    def resolveDouse (self, action_obj):
        # *** this line outdated
        action_obj.player.perpetuated["first_douse"] = 0 # no need to check if it's 1, just assign it to 0
    
        for target in action_obj.targets:
            target.perpetuated["doused_by"].append(action_obj.player.player_num) # *** still to do activations, plus removing if Arso dies
            action_obj.player.perpetuated["douses"].append(target.player_num)

        return 1
    
    def resolveBlackmail(self, action_obj):
        target = action_obj.targets[0]
        if "blackmailing" in target.active_immunities:
            target.notifications.append("Someone tried to blackmail you but you were immune!")

        else:
            noti_string = ("You were blackmailed!\n\n" 
                        "You cannot speak, except for saying 'I am blackmailed' exactly once.\n"
                        "You may vote one time, but you cannot use your vote to communicate information beyond wanting to vote for that person.\n\n")

            # *** this needs to be made optional maybe (leaving for later)
            if(target.faction >= faction_dict["non-Town"]):
                noti_string = noti_string + "Someone tried to blind you, but you are unaffected!"
            else:
                noti_string = noti_string + "You were also blinded! You did not receive any non-essential night notifications." 

            target.notifications.append(noti_string)

            self.grantTempImmunity(action_obj)
                            # Old BMer notification
                            #"You were blackmailed!\n\n" \
                            #"You cannot speak, except for saying, 'I am blackmailed,' exactly once.\n" \
                            #"You may not vote, you may only abstain, but you cannot use your abstain to communicate information.")
        return 1

    def resolveInvestigate(self, action_obj):
        if action_obj.action == "exact_investigating":
            if(action_obj.targets[0].perpetuated["doused_by"]):
                result = "Arsonist"
            else:
                result = self.getPlayerAppearance(action_obj.targets[0],"role")
            
            result = getRoleDescriptor(result)

        else:
            if(action_obj.targets[0].perpetuated["doused_by"]):
                result = investigator_categories_dict["Arsonist"]
            else:
                result = investigator_categories_dict[self.getPlayerAppearance(action_obj.targets[0],"role")]

        action_obj.player.notifications.append("Your target is " + result + "!")

        return 1

    def resolveCheck(self, action_obj):
        if action_obj.targets[0] in self.categories:
            result = self.categories[action_obj.targets[0]]
            action_obj.player.notifications.append(action_obj.targets[0] + " is " + result + "!")

        else:
            sys.exit(action_obj.targets[0] + " not found in role list for player: " + action_obj.player.player_name)

        return 1

    def queueShooting(self, action_obj):
        if hasattr(action_obj.targets[0], "transported"):
            action_obj.player.notifications.append("Your shot missed because your target was transported!")

        else:
            self.queueResolution(action_obj)

    def resolveClean(self, action_obj):
        if "cleaned_by" in action_obj.targets[0].perpetuated:
            # this seems silly, it might be. making it a set here means I don't need to add logic for 
            # cleaning the same person twice. Which I figure is probably equally computationally expensive?
            # my source is I made it the frick up
            action_obj.targets[0].perpetuated["cleaned_by"] = set(action_obj.targets[0].perpetuated["cleaned_by"])
            action_obj.targets[0].perpetuated["cleaned_by"].add(action_obj.player.player_num)
        else:
            action_obj.targets[0].perpetuated["cleaned_by"] = {action_obj.player.player_num}

        return 1

    def resolveDeliver(self, action_obj):
        num_targets = len(action_obj.targets)
        for target_ind, target in enumerate(action_obj.targets):
            if str(target.player_num) not in action_obj.player.perpetuated["delivered_potions"]:
                action_obj.player.perpetuated["delivered_potions"][str(target.player_num)] = {"night" : self.night_num}
                if num_targets == 2:
                    action_obj.player.perpetuated["delivered_potions"][str(target.player_num)]["target"] = "1st" if not target_ind else "2nd"
                                                                                        
            else:
                sys.exit("Error in resolveDeliver: " + target.player_name + " already has a potion from " + action_obj.player.player_name + ".")
        return 1

    def queueActivate(self, action_obj):
        action_obj.potion_status = {}
        for target_ind, target_num in enumerate(action_obj.targets):
            action_obj.targets[target_ind] = self.players[target_num]
            if str(target_num) in action_obj.player.perpetuated["delivered_potions"]:
                action_obj.potion_status[target_num] = action_obj.player.perpetuated["delivered_potions"][str(target_num)]
                del action_obj.player.perpetuated["delivered_potions"][str(target_num)]
            else:
                target_name = self.players[target_num].player_name
                sys.exit("Error in queueActivate: activation attempted for " + target_name + " when they don't have a potion from " + action_obj.player.player_name + ".")
            
        self.queueResolution(action_obj)

    def queueDrinkingPotion(self, action_obj):
        if "potions" in action_obj.player.perpetuated:
            action_obj.player.perpetuated["potions"] -= 1

            if action_obj.player.perpetuated["potions"] == 0:
                del action_obj.player.perpetuated["potions"]

            action_obj.targets = [action_obj.player] # *** might want to make something in action_dict indicate self targets to do this automatically. idk
            self.queueResolution(action_obj)

        else:
            sys.exit("Internal error: game.queueDrinkingPot() called for player (" +  action_obj.player.player_name + ") without a potion.")

    def queueSelfSave(self, action_obj):
        action_obj.targets = [action_obj.player]
        self.queueResolution(action_obj)
        return 1

    def queueBless(self, action_obj):
        blessed_role = action_obj.targets[0]

        if re.match(r"\A"+roles_regex+r"\Z", blessed_role): # *** can eventually do something more efficient I think
            action_obj.targets = []
            
            for player in self.players: # *** might be ways to optimize this, putting off for now
                if player.role_name == blessed_role:
                    action_obj.targets.append(player)

            if action_obj.targets:
                self.queueResolution(action_obj)

        else:
            sys.exit("Error in game.queueBless() for " + action_obj.player.player_name + " : given role (" + blessed_role + ") is not valid.")

        return 1

    def resolveVest(self, action_obj):
        action_obj.player.innate_defense |= innate_defense_dict["vest"]

    def resolveAttacks(self, resolve_obj):
        # *** TO-DO here:
        #       -add indeterminancy info
        #       -add BG/Arso interaction
        #       -fix WW "you attacked someone!" *** I think this is fine?
        # *** debug code
        #for player_num in self.atks_dict:
            #print(player_num)
            #for atk_type in self.atks_dict[player_num].actions:
                #print(atk_type)
        atks_dict = {}
        defenses_dict  = {}
        for action_type in self.resolution_dict["resolve_attacking"]:
            for action_obj in self.resolution_dict["resolve_attacking"][action_type]:
                target_num = action_obj.targets[0].player_num
                atks_dict.setdefault(target_num, atkResObject(target_num))
                atks_dict[target_num].addAction(action_obj)

        if "resolve_defending" in self.resolution_dict:
            for action_type in self.resolution_dict["resolve_defending"]:
                for action_obj in self.resolution_dict["resolve_defending"][action_type]:
                    target_num = action_obj.targets[0].player_num
                    defenses_dict.setdefault(target_num, defenseResObject(target_num))
                    defenses_dict[target_num].addAction(action_obj)
            self.resolution_dict["resolve_defending"] = defenses_dict # need this later for hexing

        attacked_players_list = [player_num for player_num in atks_dict]
        for player_num in attacked_players_list:
            if player_num in defenses_dict:
                if "protecting" in defenses_dict[player_num].actions:
                    if player_num in atks_dict:
                        if "dousing" not in atks_dict[player_num].actions: # *** make this the else statement later. Need to add Arso 
                            # *** might do this further up idk
                            atk_state = atks_dict[player_num].determineState(from_start = 1, direct_only = 1)
                            defense_state = defenses_dict[player_num].determineState(from_start = 1, skip_bg = 0)

                            # I might re-write this as conditional on atk_state but idk that it matters either way
                            while (atks_dict[player_num].state < num_atk_states) and (defenses_dict[player_num].actions["protecting"]):
                                defense_obj = defenses_dict[player_num].getAction(defense_state)
                                attack_obj = atks_dict[player_num].getAction(atk_state)

                                atks_dict.setdefault(defense_obj.player.player_num, atkResObject(defense_obj.player.player_num))
                                atks_dict[defense_obj.player.player_num].addAction(actionObject("sacrificing", defense_obj.player, [defense_obj.player]))
                                 # don't think Julian does this, but adding as a catch-all so I don't need to implement logic for a special alert when protecting and saved
                                defense_obj.player.notifications.append("You protected your target from an attack!")

                                atks_dict.setdefault(attack_obj.player.player_num, atkResObject(attack_obj.player.player_num))
                                atks_dict[attack_obj.player.player_num].addAction(actionObject("counterattacking", defense_obj.player, [attack_obj.player]))

                                defense_obj.targets[0].notifications.append("You were protected by a Bodyguard!")

                                atks_dict[player_num].actions[atk_state].pop(0)
                                defenses_dict[player_num].actions["protecting"].pop(0)

                                if (not atks_dict[player_num].actions[atk_state]): # exhausted actions in this atk state, list empty
                                    del atks_dict[player_num].actions[atk_state]
                                    atk_state = atks_dict[player_num].determineState(from_start = 1, direct_only = 1)
                            
                            if not atks_dict[player_num]: # *** remove empty entry. Needs testing
                                del atks_dict[player_num]

            if "mauling" in atks_dict[player_num].actions: # this means Bodyguard did not line up on a maul, since it'd be removed
                for maul in atks_dict[player_num].actions["mauling"]:
                    for visitor in self.players[player_num].visitors:
                    # *** updates here need tested
                        if visitor != maul.player:
                            atks_dict.setdefault(visitor.player_num, atkResObject(visitor.player_num))
                            atks_dict[visitor.player_num].addAction(actionObject("mauling_visitor", maul.player, [visitor]))
                    atks_dict[player_num].addAction(actionObject("mauling_visitor", maul.player, [self.players[player_num]]))
                del atks_dict[player_num].actions["mauling"]

        attacked_players_list = [player_num for player_num in atks_dict]

        # run self.resolveRegularAtks once with mafia_subset option set to True if Mafia members have a shield.
        # this will find the members eligible for a shield, and then this conditional carries on to remove that shield from all other 
        if self.night_num <= 2 and getattr(self.mafia_obj, "shield", 0):
            attacked_mafia_list = [player_num for player_num in attacked_players_list if self.players[player_num].player_name in self.mafia_obj.members_dict]
            if attacked_mafia_list: 
                self.resolveRegularAtks(atks_dict, defenses_dict, attacked_mafia_list, mafia_subset=True)
                # randomly choose attack from attacks at first priority
                if self.mafia_obj.first_attacks_on_shield:
                    r.shuffle(self.mafia_obj.first_attacks_on_shield)
                    for member in self.mafia_obj.members_dict:
                        if member != self.mafia_obj.first_attacks_on_shield[0].targets[0].player_name:
                            self.mafia_obj.members_dict[member].useShield()

        self.resolveRegularAtks(atks_dict, defenses_dict, attacked_players_list)

            # We could remove entry from attacked list here if there were a reason to do that
        # *** debug code
        #print("After")
        #for player_num in self.atks_dict:
        #    print(player_num)
        #    for atk_type in self.atks_dict[player_num].actions:
        #        print(atk_type)

        return 1

    def resolveRegularAtks(self, atks_dict, defenses_dict, attacked_players_list, mafia_subset = False):
        for player_num in attacked_players_list:
            atk_state = atks_dict[player_num].determineState(from_start = 1)
                        
            if player_num in defenses_dict:
                defense_state = defenses_dict[player_num].determineState(from_start = 1, skip_bg = 1) # *** I think I can improve this but idc rn
            else:
                defense_state = None

            while (atks_dict[player_num].state < num_atk_states):
                attack_obj = atks_dict[player_num].getAction(atk_state)

                if (attack_obj.action == "mauling") | (attack_obj.action == "mauling_visitor") | (attack_obj.action == "alerting"):
                    # *** can be made better I think
                    self.players[attack_obj.player.player_num].notifications.append("You attacked someone!")

                # using the state condition prevents issues like inapplicable BGs from being an issue # *** need to think about this again lol
                if defense_state and not (
                # also check for blessing and a Town attack (bless does not save in that case). 
                # This method only works because blessing is the last defense state and all Town attacks are prioritized.
                defenses_dict[player_num].state == defense_state_map["blessing"] and atks_dict[player_num].state <= atk_state_map["shooting"]): 
                    defense_obj = defenses_dict[player_num].getAction(defense_state)

                    defense_state = self.resolveAtkDefense(attack_obj, defenses_dict, defense_obj, defense_state, player_num)

                else:
                    attacked_player = self.players[player_num]

                    atk_stopped = (atk_flags[attack_obj.action] & attacked_player.innate_defense)

                    if mafia_subset == True:
                        if atk_stopped:
                            if attack_obj.priority < self.mafia_obj.first_atk_priority:
                            # collect all attacks of lowest priority in list
                                self.mafia_obj.first_atk_priority = attack_obj.priority
                                self.mafia_obj.first_attacks_on_shield = [attack_obj]
                            elif attack_obj.priority == self.mafia_obj.first_atk_priority:
                                self.mafia_obj.first_attacks_on_shield.append(attack_obj)
                        break
                    # cases:
                    # Night Immunity, vesting, shields
                    
                    atk_stopped = atk_stopped & -atk_stopped
                    # I did all this just to avoid having to check down the list of conditions each time.
                    # Ultimately it probably was not worth it whatsoever, especially on the readability side of things. 
                    # Uh, oh well ig. It was fun or something (it wasn't, really. maybe I learned something? /cope)
                    if atk_stopped:
                        self.resolveInnateDefense(attack_obj, attacked_player, atk_stopped)
                    else:
                        self.successfulAttack(attack_obj, attacked_player)

                atks_dict[player_num].actions[atk_state].pop(0)
                if (not atks_dict[player_num].actions[atk_state]): # exhausted actions in this atk state, list empty
                    del atks_dict[player_num].actions[atk_state]
                    atk_state = atks_dict[player_num].determineState(from_start = 1) # *** surely from_start should be 0 here? test

    def resolveAtkDefense(self, attack_obj, defenses_dict, defense_obj, defense_state, player_num):
        self.active_defense_res_dict[defense_obj.action](defense_obj, self.players[player_num])

        if action_dict[attack_obj.action]["is_visit"]:
            self.players[attack_obj.player.player_num].notifications.append("Your attack failed!")

        defenses_dict[player_num].actions[defense_state].pop(0)

        if (not defenses_dict[player_num].actions[defense_state]): # exhausted actions in this atk state, list empty
            del defenses_dict[player_num].actions[defense_state]
            defense_state = defenses_dict[player_num].determineState(from_start = 1, skip_bg = 1)

        return defense_state

    def resolveInnateDefense(self, attack_obj, attacked_player, cause):
        if action_dict[attack_obj.action]["is_visit"]:
            attack_obj.player.notifications.append("Your attack failed!")
            # because failure notifications filter easily on "is_visit" and only Mafioso has something to manage when failing, 
            # I don't think a map or class function makes sense here. But might add if it becomes more complex
            # note "mauling" is a visit that wouldn't get a failure notification, but we've changed it to "mauling_visitor" by now (sneaky hehe)
            if attack_obj.action == "mafioso_killing":
                attack_obj.player.perpetuated["shot"] = 1 # restore Mafioso shot on failure

        attacked_player.notifications.append(self.innate_defense_res_dict[cause])
        # shield is the only innate defense that needs to be managed. If that changes maybe make a map for it
        if cause & innate_defense_dict["shield"]: # *** do I use mafia_shield? check
            attacked_player.useShield()

    def resolveActivate(self, defense_obj, attacked_player):
        night_delivered = defense_obj.potion_status[attacked_player.player_num]["night"]

        if night_delivered == 0:
            defense_obj.player.notifications.append("Someone tried to attack you but you saved yourself!")
        else:
            attacked_player.notifications.append("Someone tried to attack you but you were saved!")

            if "target" in defense_obj.potion_status[attacked_player.player_num]:
                target_order = defense_obj.potion_status[attacked_player.player_num]["target"]
                defense_obj.player.notifications.append("Someone tried to attack your " + target_order + " N" + str(night_delivered) + " target but you saved them!")
            else:
                defense_obj.player.notifications.append("Someone tried to attack your N" + str(night_delivered) + " target but you saved them!")

        return

    def resolveDrinkingPotion(self, defense_obj, attacked_player):
        attacked_player.notifications.append("Someone tried to attack you but your potion saved you!") # *** verify
        return
    
    def resolveSave(self, defense_obj, attacked_player):
        defense_obj.player.notifications.append("Someone tried to attack your target but you saved them!")
        
        attacked_player.notifications.append("Someone tried to attack you but you were saved!")
        return

    def resolveSelfSave(self, defense_obj, attacked_player):
        attacked_player.notifications.append("Someone tried to attack you but you saved yourself!")

        attacked_player.perpetuated["self-save"] = 1 # restore self-save on success
        return

    def resolveBless(self, defense_obj, attacked_player):
        role_string = getRoleDescriptor(defense_obj.targets[0].role_name)
        
        defense_obj.player.notifications.append("Someone tried to attack " + role_string + " but you saved them!")

        attacked_player.notifications.append("Someone tried to attack you but you were saved!")
        return

    def successfulAttack(self, attack_obj, attacked_player):
        # *** TO-DO: Technically need to make this optional
        if attack_obj.action == "stabbing":
            self.players[attacked_player.player_num].cleaned = 1

        # *** idk that this needs to be its own function, assess
        self.killPlayer(attacked_player.player_num, attack_obj)

        if re.match("sh", attack_obj.action) and attacked_player.faction == faction_dict["Town"]:
            # *** this was "killed" last I received it, I am rebelling against that or smth
            attack_obj.player.notifications.append("You shot a member of the Town! You will die of guilt tomorrow night.")
            attack_obj.player.perpetuated["bullets"] = 0
            if attack_obj.player.player_num in self.scheduled_actions:
                self.scheduled_actions[attack_obj.player.player_num].append("dying from guilt")
            else:
                self.scheduled_actions[attack_obj.player.player_num] = ["dying from guilt"]

        # *** needs all the logic surrounding disguises and cleans. Also need to figure out announcement order.
        if(self.players[attacked_player.player_num].role_name == "Retributionist"):
            if self.players[attacked_player.player_num].actions:
                rev_player_num = self.players[attacked_player.player_num].actions[0].targets[0]
                self.players[rev_player_num].perpetuated["living_status"] = 1
                self.narrator_announcements.append(self.players[rev_player_num].player_name + " WAS REVIVED BY THE RETRIBUTIONIST!")

    def resolveHexes(self, action_obj):
        if not self.town_death:
            if "resolve_defending" in self.resolution_dict:
                if type(next(iter(self.resolution_dict["resolve_defending"]))) is str: # game.resolveAttacks wasn't ever run, so we need to re-format the data
                    defenses_dict = {}
                    for action_type in self.resolution_dict["resolve_defending"]:
                        for action_obj in self.resolution_dict["resolve_defending"][action_type]:
                            target_num = action_obj.targets[0].player_num
                            defenses_dict.setdefault(target_num, defenseResObject(target_num))
                            defenses_dict[target_num].addAction(action_obj)
                else:
                    defenses_dict = self.resolution_dict["resolve_defending"] # we ran game.resolveAttacks earlier and we're sorted already
            else:
                defenses_dict = {}

            r.shuffle(self.resolution_dict["resolve_hexing"]["hexing"])
            
            while self.resolution_dict["resolve_hexing"]["hexing"] and not self.town_death:
                atk_obj = self.resolution_dict["resolve_hexing"]["hexing"][0]
                if self.getTargetPlayer(atk_obj.targets[0]).faction == faction_dict["Town"]:
                    self.processVisit(atk_obj)
                    if not atk_obj.cancelled: # *** ok so I need to now check for if Vet or Trapper kill Necro on hex... yay
                        target = atk_obj.targets[0]
                        if target.player_num in defenses_dict:
                            defense_state = defenses_dict[target.player_num].determineState(from_start = 1, skip_bg = 0) # *** I think I can improve this but idc rn
                        else:
                            defense_state = None

                        if defense_state:
                            defense_obj = defenses_dict[target.player_num].getAction(defense_state)
                            if defenses_dict[target.player_num].state == 0: # protecting is state 0. I figure this is more efficient than string comparison
                                # resolveAtkDefend does this for us. I might implement a BG f'n and use it here too, idk. 
                                defense_obj.targets[0].notifications.append("You were protected by a Bodyguard!")
                                defenses_dict[target.player_num].actions[defense_state].pop(0)
                                if (not defenses_dict[target.player_num].actions[defense_state]):
                                    del defenses_dict[target.player_num].actions[defense_state]
                                
                                # we can let the counterattack be handled by queueResolution and calling resolveAttacks again, 
                                # but the sacrifice we need to resolve here because it may affect if a Townie has died or not
                                # *** DO NOTE, decent odds there may be corner cases here I am not covering appropriately.
                                self.queueResolution(actionObject("counterattacking", defense_obj.player, [atk_obj.player]))

                                defense_obj.player.notifications.append("You protected your target from an attack!")
                                sacrifice_obj = actionObject("sacrificing", defense_obj.player, [defense_obj.player])
                                if sacrifice_obj.player.player_num in defenses_dict: # checking for a defense other than BG
                                    sac_defense_state = defenses_dict[sacrifice_obj.player.player_num].determineState(from_start = 1, skip_bg = 1)
                                else:
                                     sac_defense_state = None

                                if sac_defense_state: # resolve attack either given either a defense or the attack is successful
                                    sac_defense_obj = defenses_dict[sacrifice_obj.player.player_num].getAction()
                                    self.resolveAtkDefense(sacrifice_obj,  defenses_dict, sac_defense_obj, sac_defense_state, sacrifice_obj.player.player_num)
                                else:
                                    if sacrifice_obj.player.faction == faction_dict["Town"]: # you laugh but technically a Necro can sacrfice itself for a Townie against another Necro's hex. 
                                        self.town_death = 1
                                    self.successfulAttack(sacrifice_obj, sacrifice_obj.player)
                            
                            else: # Necro hex into a defense other than protect
                                self.resolveAtkDefense(atk_obj, defenses_dict, defense_obj, defense_state, target.player_num)

                        else: # Necro hex into no defense
                            # hexing is just a basic attack. this avoids placing it in atk_flags
                            atk_stopped = (atk_flags["general_killing"] & target.innate_defense)  

                            atk_stopped = atk_stopped & -atk_stopped
                            if atk_stopped:
                                self.resolveInnateDefense(atk_obj, target, atk_stopped)
                            else:
                                self.successfulAttack(atk_obj, target)
                                self.town_death = 1
                else:
                    atk_obj.player.notifications.append("Your hex would have activated, but your target is not a member of the Town!")

                self.resolution_dict["resolve_hexing"]["hexing"].pop(0)

    def resolveDeathDelivers(self, resolution_obj):
        for dead_alch_act_obj in self.resolution_dict["resolve_death_delivering"]["death_delivering"]:
            for player_num in dead_alch_act_obj.targets:
                self.players[player_num].gainPotion()

            del dead_alch_act_obj.player.perpetuated["delivered_potions"]
    
    def getPlayerAppearance(self, player, use_case = None):
        if (use_case == "role"):
            return self.players[player.perpetuated["appearance"]].role_name
        elif (use_case == "name"):
            return self.players[player.perpetuated["appearance"]].player_name
        else:
            return self.players[player.perpetuated["appearance"]]
     
    def targetText2PlayerNum(self, target): # finds where a target (passed as string) is in the player list
        target_location = -99
        for location_ind, player in enumerate(self.players):
            if (player.player_name == target):
                target_location = location_ind
            # *** can probably put a break here, or just make players a dict tbh
        
        if(target_location == -99): # I don't think this can even happen
            sys.exit("Target not found in player list: " + target)
        return target_location
    
    def getTargetPlayer(self, target_ind): # takes the target_ind (int) and uses it to index player_locations, which indexes players
        return self.players[self.player_locations[target_ind]]
    
    def getTargetPlayerAbs(self, target_ind): # I might never use this, probably just easier to do it directly.
        return self.players[target_ind] 

    def resolveBinds(self, action_obj):
        eval_obj = evalObject(self.resolution_dict[action_obj.action]["binding"], len(self.players)) # *** if I'm not lazy I probably change this to a dict at some point
        node_list = self.buildNodeList(eval_obj)

        for node_set in node_list:
            living_players = set()
            death_in_set = 0

            LB_noti_map = {
                0 : "Neither of your targets are members of the Town!",
                1 : "One of your targets is a member of the Town!",
                2: "Both of your targets are members of the Town!"
            }

            for action in node_set["actions"]:
                target_alignment = ((action.targets[0].faction == faction_dict["Town"])
                                    + (action.targets[1].faction == faction_dict["Town"]))

                noti = LB_noti_map[target_alignment] if target_alignment in LB_noti_map else sys.exit("LB Alignment Error")
                action.player.notifications.append(noti)
            # note living players in set. If dead player found, set death_in_set to 1
            for player_num in node_set["targets"]:
                if self.players[player_num].perpetuated["living_status"]:
                    living_players.add(player_num)
                else:
                    death_in_set = 1

            # kill the living players in the set if death_in_set is 1
            if death_in_set == 1:
                for player_num in living_players:
                    self.killPlayer(player_num, action_obj)
        return 1
    
    def resolveTransports(self, resolve_obj):
        # *** Add back (needs fixed) if Jailor added back
        #if action_obj.targets[0].jailed == 1:
        #    action_obj.player.notifications.append("Your transport failed!")
        #    action_obj.targets[0].notifications.append("Someone tried to transport you, but you were in jail!")
        #elif action_obj.targets[1].jailed == 1:
        #    action_obj.player.notifications.append("Your transport failed!")
        #    action_obj.targets[1].notifications.append("Someone tried to transport you, but you were in jail!")
        cancel_list = []
        for remaining_action in self.action_queue:
            if(remaining_action.cancelled == 0):
                if (remaining_action.action == "blocking") | (remaining_action.action == "controlling"):
                    cancel_list.append(remaining_action)
                elif (remaining_action.priority > action_dict["blocking"]["priority"]):
                    break  
        num_players = len(self.players)

        # *** This comment was outdated and I updated affected_locations, but idk what else is wrong rn. Check
        # eval_obj has attributes:
        # -transports_list: list of len num_players. At the index corresponding to their player_num, this list will be None if 
        #       the players is not transporting and will be a sub-list of the player's transport action objects if they are. 
        # -cancel_list: list of len num_players. At the index corresponding to player_num, this list will be None if no cancellation
        #       objects are targetted at the player and will be a sub-list of the corresponding cancellation action objects if they are.
        # -affected_locations: list of len num_players. At the index corresponding to their player_num, will be 0 if they are not being
        #       transported, and 1 if they are. 
        # -nodes_to_eval: initialized to empty list. Used to hold eval status (0: eval not needed, 1: eval needed, 2: remove node) of
        #       the transport node sets constructed by buildNodeList.
        # -nxt_nodes_to_eval: initialized to empty list. Used to hold eval status (0: eval not needed, 1: eval needed, 2: remove node) of
        #       the transport node sets constructed by buildNodeList. Kept separately so that for loop can iterate through 
        #       nodes_to_eval without affecting the status the nodes should have as of the last pass. 
        
        eval_obj = evalObject(self.resolution_dict["resolve_transporting"]["transporting"], num_players, cancel_list) # *** need to test
        # *** also I know I thought about this before, but can the double layers here really not be fixed? idk. think about sometime maybe
  
        node_list = self.buildNodeList(eval_obj, update_eval=True) 

        # check for transporters that have a cancellation on their location and are not being transported. Cancel their actions first. 
        for i in range(num_players): 
            if (eval_obj.cancel_list[i]) and (eval_obj.actions_list[i]) and (eval_obj.affected_locations[i] == 0):
                self.cancelNodeAction(eval_obj, node_list, i)

        while eval_obj.nxt_nodes_to_eval:
            eval_obj.nodes_to_eval = eval_obj.nxt_nodes_to_eval.copy()
            eval_obj.nxt_nodes_to_eval = []

            for node_set in eval_obj.nodes_to_eval:
                for location in node_set["targets"]:
                    self.player_locations[location] = self.players[location].player_num
                
                swap_node_list = [swap_node for swap_node in node_set["targets"] if (node_set["targets"][swap_node] == 1)]       
                r.shuffle(swap_node_list)
                num_swaps = len(swap_node_list)
                
                for ind in range(num_swaps - 1):
                    self.player_locations[swap_node_list[ind]] = swap_node_list[ind + 1]
                self.player_locations[swap_node_list[num_swaps - 1]] = swap_node_list[0]

                #transported_player_nums = list(node_set.keys())
                #for player_num in transported_player_nums:
                players_to_cancel = []
                for player_num in node_set["targets"]:
                    if eval_obj.actions_list[player_num] and eval_obj.cancel_list[self.player_locations.index(player_num)]:
                        players_to_cancel.append(player_num)

                for player_num in players_to_cancel:
                    self.cancelNodeAction(eval_obj, node_list, player_num)

            num_nodes = len(eval_obj.nxt_nodes_to_eval)

        # set notifications for transported targets
        for node_set in node_list:
            for target in node_set['targets']:
                self.players[target].transported = 1 # *** temporary implementation for shooting ?
                for noti in range(node_set['targets'][target]):
                    self.players[target].notifications.append("You were transported!")

        # determine notifications for transporters that are transported into a block or control
        for i in range(num_players):
            if self.players[self.player_locations[i]].blocked > 0 or self.players[self.player_locations[i]].controlled > 0:  
                blocks_on_location = 0
                controls_on_location = 0
                if eval_obj.cancel_list[i]:
                    for cancellation in eval_obj.cancel_list[i]:
                        if cancellation.action == "blocking":
                            blocks_on_location += 1
                        elif cancellation.action == "controlling":
                            controls_on_location += 1
                
                num_diff = self.players[self.player_locations[i]].blocked - blocks_on_location
                for noti_num in range(num_diff):
                    self.players[self.player_locations[i]].notifications.append("You were transported into a block!") # *** get exact noti
                
                num_diff = self.players[self.player_locations[i]].controlled - controls_on_location
                for noti_num in range(num_diff):
                    self.players[self.player_locations[i]].notifications.append("You were transported into a control!")

    def buildNodeList(self, eval_obj, update_eval = False):
        node_list = []
        num_nodes = 0

        for player_actions in eval_obj.actions_list:
            if(player_actions): # index is None if no action is occuring
                for action in player_actions:
                    if(action): 
                        num_nodes = self.addNode(node_list, action, eval_obj, num_nodes, update_eval)
                                         
        return node_list      

    def cancelNodeAction(self, eval_obj, node_list, acting_player_num, same_night = True):
    # same_night used to indicate visitors need to be removed (i.e. from Transports)
            if(hasattr(eval_obj, "cancel_list")):
                for action_obj in eval_obj.actions_list[acting_player_num]:
                    action_obj.cancelled = 1

                for cancellation in eval_obj.cancel_list[self.player_locations.index(acting_player_num)]:
                    if cancellation.action == "blocking":
                        self.players[acting_player_num].blocked += 1 
                    elif cancellation.action == "controlling":
                        self.players[acting_player_num].controlled += 1 
    
            for action_obj in eval_obj.actions_list[acting_player_num]:
                node_set = eval_obj.node_set_by_player[action_obj.targets[0].player_num]
                
                now_static_targets = 0
    
                for target in action_obj.targets:
                    if same_night:
                        target.visitors.remove(self.players[acting_player_num])
    
                    node_set["targets"][target.player_num] -= 1
                    if node_set["targets"][target.player_num] < 1:
                        now_static_targets += 1
                        node_set["targets"].pop(target.player_num, None)
                        #eval_obj.affected_locations[target] = 0

                        if(hasattr(eval_obj, "cancel_list")):
                            self.player_locations[target.player_num] = target.player_num
                            if eval_obj.actions_list[target.player_num] and eval_obj.cancel_list[target.player_num]:
                                self.cancelNodeAction(eval_obj, node_list, target.player_num) # recursive cancellations
    
                node_set["actions"].remove(action_obj)
    
                if(now_static_targets == 2): # both targets had only one action affecting them
                    node_list.remove(node_set)
                    if(node_set in eval_obj.nxt_nodes_to_eval):
                        eval_obj.nxt_nodes_to_eval.remove(node_set)
                    for target_num in node_set["targets"]:
                        eval_obj.node_set_by_player[target_num] = None
    
                elif(now_static_targets == 0): # need to check for node split
                    #action_inds = [action.player.player_num for action in node_set["actions"]]
                    # *** game object should just store number of players at this point
                    temp_eval_obj = evalObject(node_set["actions"], len(self.players))
                    split_node_sets = self.buildNodeList(temp_eval_obj)
                    if (split_node_sets[0] != node_set):
                        node_list.remove(node_set)
                        if(node_set in eval_obj.nxt_nodes_to_eval):
                            eval_obj.nxt_nodes_to_eval.remove(node_set)

                        node_list.append(split_node_sets[0])
                        node_list.append(split_node_sets[1])

                        eval_obj.nxt_nodes_to_eval.append(split_node_sets[0])
                        eval_obj.nxt_nodes_to_eval.append(split_node_sets[1])
    
                        #node_list_len = len(node_list)

                        for new_set in split_node_sets:
                            for target_num in new_set["targets"]:
                                eval_obj.node_set_by_player[target_num] = new_set
                        #for target in node_list[node_list_len - 1]["targets"]:
                            #eval_obj.affected_locations[target] = node_list_len - 1
                            #transport.node = node_list[node_list_len - 1]

                else:
                    # *** do I want to set something to update if cancelling when there are still 2 or more targeting the node blah blah
                    if(node_set not in eval_obj.nxt_nodes_to_eval):
                        eval_obj.nxt_nodes_to_eval.append(node_set)
            eval_obj.actions_list[acting_player_num] = None

    def addNode(self, node_list, action, eval_obj, num_nodes, update_eval):
        node_set_by_player = eval_obj.node_set_by_player
        t0 = action.targets[0].player_num
        t1 = action.targets[1].player_num
            
        if (node_set_by_player[t0]) or (node_set_by_player[t1]):
            if (node_set_by_player[t0]) and (node_set_by_player[t1] and (node_set_by_player[t0] is not node_set_by_player[t1])):
                node_set = node_set_by_player[t0]
                merging_nodes = node_set_by_player[t1]
                #node_ind = node_list.index(node)
                node_set.update(merging_nodes)

                for merge_player_num in merging_nodes["targets"]:
                    node_set_by_player[merge_player_num] = node_set

                node_list.remove(merging_nodes)
                num_nodes -= 1

            elif not node_set_by_player[t0]:
                node_set_by_player[t0] = node_set_by_player[t1]

            elif not node_set_by_player[t1]: # I don't think there are logically any other cases but it's fine
                node_set_by_player[t1] = node_set_by_player[t0]
                
            node_set = node_set_by_player[t0]
            node_set["targets"][t0] = node_set["targets"].get(t0, 0) + 1
            node_set["targets"][t1] = node_set["targets"].get(t1, 0) + 1
            node_set["actions"].append(action)

            # not tracking nxt_nodes_to_eval for split node calls
            # only want to mark node for re-eval if something changes, so increasing both targets to 3 and beyond does not mark
            if (update_eval) and (node_set["targets"][t0] <= 2) and (node_set["targets"][t0] <= 2):
                if(node_set not in eval_obj.nxt_nodes_to_eval):
                    eval_obj.nxt_nodes_to_eval.append(node_set) # *** I think what was meant to happen here was I need to make this a set
                    #eval_obj.nxt_nodes_to_eval.add(node_set) # *** fix

        else:
            node_list.append({"targets" : {t0: 1, t1: 1}, "actions" : [action]})
            node_set_by_player[t0] = node_list[-1]
            node_set_by_player[t1] = node_list[-1] 
            num_nodes = num_nodes + 1 # *** don't think I need to track this anymore

            if (update_eval): # *** fix
                eval_obj.nxt_nodes_to_eval.append(node_list[-1])

        return num_nodes

    # *** Complete testing and test cases still need to be developed
    def resolveDisguises(self, resolution_obj): 
        old_disguises = []
        for player in self.players:
            if "active_disguise" in player.perpetuated:
                if(player.perpetuated["active_disguise"][0] >= 0):
                    old_disguises.append(actionObject("disguising", player, [self.players[player_num] for player_num in player.perpetuated["active_disguise"]]))
        eval_obj = evalObject(old_disguises, len(self.players))

        node_list = self.buildNodeList(eval_obj)
        num_nodes = len(node_list)

        for new_disguise in self.resolution_dict["resolve_disguising"]["disguising"]:
            active_disguise = eval_obj.actions_list[new_disguise.player.player_num]
            #print(eval_obj.actions_list)
            if active_disguise: 
                # *** Right now there can only ever be one active disguise per player, would need to re-write if that changes
                self.cancelNodeAction(eval_obj, node_list, new_disguise.player.player_num, same_night=False)
                t0 = active_disguise[0].targets[0]
                t1 = active_disguise[0].targets[1]
                t0.perpetuated["appearance"] = t0.player_num
                t1.perpetuated["appearance"] = t1.player_num

            num_nodes = self.addNode(node_list, new_disguise, eval_obj, num_nodes, update_eval=True)

            new_disguise.player.perpetuated["active_disguise"] = [new_disguise.targets[0].player_num, new_disguise.targets[1].player_num]
        
        # don't need to update nxt_nodes_to_eval because this one doesn't loop, as opposed to the transport resolution
        for node_set in eval_obj.nxt_nodes_to_eval:
            swap_node_list = [swap_node for swap_node in node_set["targets"] if (node_set["targets"][swap_node] == 1)]    

            r.shuffle(swap_node_list)
            num_swaps = len(swap_node_list)
            for ind in range(num_swaps - 1):
                self.players[swap_node_list[ind]].perpetuated["appearance"] = swap_node_list[ind + 1]
            self.players[swap_node_list[(num_swaps - 1)]].perpetuated["appearance"] = swap_node_list[0]

            # This section can be un-commented to debug disguises
            #for swap_node in swap_node_list:
                #print(self.players[swap_node].player_name + " is appearing as " + self.players[self.players[swap_node].perpetuated["appearance"]].player_name)

## Object Definitions for Use in Game Class
class resObject: 
    def __init__(self, player_num):
        self.player_num = player_num
        self.actions = {}

    def addAction(self, action_to_add):
        action_type = action_to_add.action
        if action_type in self.actions:
            self.actions[action_type].append(action_to_add)
        else:
            self.actions[action_type] = [action_to_add]

class atkResObject(resObject):
    def __init__(self, player_num):
        super().__init__(player_num)
        self.state = -1 # set uninitialized state to -1
    
    def determineState(self, from_start = 0, direct_only = False):
        if (from_start) | (self.state == -1):
            self.state = 0

        while self.state < num_atk_states: 
            atk_state = atk_state_map[self.state]
            if direct_only:
                if atk_state == "general_killing": # BG targets general Mafia kills before Mafioso kills ig probably idk (used to do GF before Mafioso)
                    atk_state = "mafioso_killing"
                elif atk_state == "mafioso_killing":
                    atk_state = "general_killing"

            if (atk_state in self.actions) and ((not direct_only) | action_dict[atk_state]["is_visit"]):
                r.shuffle(self.actions[atk_state])
                return atk_state
            else:
                self.state += 1

        return None

    def getAction(self, atk_state = None): # I accept the input for the BG cases that change the state mapping. idk why I always pass it in anyways, idk whatever ig
        if not atk_state: 
            atk_state = atk_state_map[self.state]
        return self.actions[atk_state][0]
    
class defenseResObject(resObject):
    def __init__(self, player_num):
        super().__init__(player_num)
        self.state = -1 # set uninitialized state to -1

    def addAction(self, action_to_add):
        if action_to_add.action in defense_state_map:
            action_type = action_to_add.action
        else:
            action_type = "saving" # drinking potion and activating take the same priority as saving
            # *** arguably then I should change the way states work to not care about the particular action, though. hmm

        if action_type in self.actions:
            self.actions[action_type].append(action_to_add)
        else:
            self.actions[action_type] = [action_to_add]
    

    def determineState(self, from_start = 0, skip_bg = 1):
        if (from_start) | (self.state == -1):
            if skip_bg:
                self.state = 1
            else:
                self.state = 0
        while self.state < num_defense_states:
            if (defense_state_map[self.state] in self.actions):
                defense_state = defense_state_map[self.state]
                r.shuffle(self.actions[defense_state])
                return defense_state
            else:
                self.state += 1

        return None

    def getAction(self, defense_state = None):
        if not defense_state:
            defense_state = defense_state_map[self.state]
        return self.actions[defense_state][0]

class bindResObject:
    def __init__(self, player_num):
        super().__init__(player_num)


# *** This very plausibly belongs in global_def.py, but then so should the classes. Or maybe separate file for game class f'ns/classes.
res_obj_map = {
    "resolve_attacking" : atkResObject,
    "resolve_defending" : defenseResObject
}

class actionObject:
    def __init__(self, action, player = None,  targets = None):
        self.action = action
        self.player = player
        # *** I may want to allow custom priorities, tbd
        self.priority = action_dict[action]["priority"]
        self.targeted = action_dict[action]["targeted"]
        self.targets = targets
        self.is_visit = action_dict[self.action]["is_visit"]
        self.cancelled = 0

class evalObject:
    def __init__(self, action_list, num_players, cancel_list = None):
        self.actions_list = [None] * num_players
        self.node_set_by_player = [None] * num_players
        self.nodes_to_eval = []
        self.nxt_nodes_to_eval = []

        # 0 indicates the player is not being affected by any node action,
        # 1 indicates player is affected by at least one 
        self.affected_locations = [0] * num_players

        for action in action_list:
            if self.actions_list[action.player.player_num]:
                self.actions_list[action.player.player_num].append(action)
            else:
                self.actions_list[action.player.player_num] = [action]
            
            for target in action.targets: 
                self.affected_locations[target.player_num] = 1

        if cancel_list is not None:
            self.cancel_list = [None] * num_players
            for cancellation in cancel_list:
                if self.cancel_list[cancellation.targets[0]]: # *** as implemented currently, this should still work. still a player number instead of a player object.
                    self.cancel_list[cancellation.targets[0]].append(cancellation)
                else:
                    self.cancel_list[cancellation.targets[0]] = [cancellation] # target is in a list  

class roleSlot:
    def __init__(self, slot_name, role_name):
        self.slot_name = slot_name
        self.role_name = role_name
        