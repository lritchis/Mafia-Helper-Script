from mafia_helper import *
import sys
import json
from json_helper import json_default
from pathlib import Path

# input format: vote_target, status_file, action_file

if (len(sys.argv) >= 3):
    status_file = sys.argv[2]
    action_file = sys.argv[3]

else:
    import tkinter as tk
    from tkinter import filedialog

    root = tk.Tk()
    root.withdraw()

    status_file = filedialog.askopenfilename(filetypes=[("JSON Files", ".JSON")])

    action_file = filedialog.askopenfilename(filetypes=[("Text Files", ".txt")])

if not status_file: ## user opts not to select a file
    sys.exit("No status file selected. Ending program.")

if not action_file: ## user opts not to select a file
    sys.exit("No action file selected. Ending program.")

##*** Check if file is formatted properly
# initialize game object, where all data is stored
if(len(sys.argv) >= 2):
    vote_target = sys.argv[1]
else:
    vote_target = None
game_var = game(status_file,action_file, vote_target)

# Make directory for output data
Path("MafiaHelper Out").mkdir(exist_ok=True)
Path("MafiaHelper Out/" + game_var.filename + "/").mkdir(exist_ok=True)
Path("MafiaHelper Out/" + game_var.filename + "/" + "Night " + str(game_var.night_num) + "/").mkdir(exist_ok=True)
save_path = str(Path.cwd()) + "/MafiaHelper Out/" + game_var.filename + "/" + "Night " + str(game_var.night_num) + "/"

notifications_file = open(save_path + game_var.filename + " " + "Night " + str(game_var.night_num) + " notifications.txt",'w')
game_var.writeNotifications(notifications_file)

game_var.json_data["filename"] = game_var.filename
game_var.json_data["night"] = game_var.night_num
game_var.json_data["role_slots"] = game_var.categories
game_var.json_data["scheduled_actions"] = game_var.scheduled_actions

num_players = len(game_var.players)
for i in range(num_players):
    game_var.json_data["players"][game_var.players[i].player_name] = {}
    game_var.json_data["players"][game_var.players[i].player_name]["player_num"] = game_var.players[i].player_num
    game_var.json_data["players"][game_var.players[i].player_name]["role"] = game_var.players[i].role_name
    game_var.json_data["players"][game_var.players[i].player_name]["perpetuated"] = game_var.players[i].perpetuated

with open(save_path + game_var.filename + " evaled status.json",'w') as json_file:
    json.dump(game_var.json_data, json_file, indent=4, default=json_default)
# write to notifications file
# *** Add writing to notifications file
notifications_file.close()