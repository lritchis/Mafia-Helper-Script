from mafia_helper import *
import sys
import json
from json_helper import json_default
from pathlib import Path
import tkinter as tk
from tkinter import filedialog

root = tk.Tk()
root.withdraw()

# I think I should either make a UI or just create a file structure, idk
# *** Variable naming convention in this file is not correct
statusFile = filedialog.askopenfilename(filetypes=[("JSON Files", ".JSON")])
if not statusFile: ## user opts not to select a file
    print("No status file selected. Ending program.")
    sys.exit()

actionFile = filedialog.askopenfilename(filetypes=[("Text Files", ".txt")])
if not actionFile: ## user opts not to select a file
    print("No action file selected. Ending program.")
    sys.exit()

##*** Check if file is formatted properly
# initialize game object, where all data is stored
if(len(sys.argv) >= 2):
    vote_target = sys.argv[1]
else:
    vote_target = None
gameVar = game(statusFile,actionFile, vote_target)

# Make directory for output data
Path("MafiaHelper Out").mkdir(exist_ok=True)
Path("MafiaHelper Out\\" + gameVar.filename + "\\").mkdir(exist_ok=True)
Path("MafiaHelper Out\\" + gameVar.filename + "\\" + "Night " + str(gameVar.night_num) + "\\").mkdir(exist_ok=True)
savePath = str(Path.cwd()) + "\\MafiaHelper Out\\" + gameVar.filename + "\\" + "Night " + str(gameVar.night_num) + "\\"

notificationsFile = open(savePath + gameVar.filename + " " + "Night " + str(gameVar.night_num) + " notifications.txt",'w')
gameVar.writeNotifications(notificationsFile)

gameVar.json_data["filename"] = gameVar.filename
gameVar.json_data["night"] = gameVar.night_num
gameVar.json_data["role_slots"] = gameVar.categories

num_players = len(gameVar.players)
for i in range(num_players):
    gameVar.json_data["players"][gameVar.players[i].player_name] = {}
    gameVar.json_data["players"][gameVar.players[i].player_name]["player_num"] = gameVar.players[i].player_num
    gameVar.json_data["players"][gameVar.players[i].player_name]["role"] = gameVar.players[i].role_name
    gameVar.json_data["players"][gameVar.players[i].player_name]["perpetuated"] = gameVar.players[i].perpetuated

with open(savePath + gameVar.filename + " evaled status.json",'w') as json_file:
    json.dump(gameVar.json_data, json_file, indent=4, default=json_default)
# write to notifications file
# *** Add writing to notifications file
notificationsFile.close()