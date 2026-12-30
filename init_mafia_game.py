from mafia_helper import *
import sys
import json
from json_helper import json_default
from pathlib import Path


if (len(sys.argv) >= 2):
    game_file = sys.argv[1]
else:
    import tkinter as tk
    from tkinter import filedialog
    root = tk.Tk()
    root.withdraw()
    
    game_file = filedialog.askopenfilename(filetypes=[("Text Files", ".txt")])

if not game_file: ## user opts not to select a file
    sys.exit("No file selected. Ending program.")

##*** Check if file is formatted properly
# initialize game object, where all data is stored
gameVar = game(game_file)

# Make directory for output data
Path("MafiaHelper Out").mkdir(exist_ok=True)
Path("MafiaHelper Out/" + gameVar.filename + "/").mkdir(exist_ok=True)
Path("MafiaHelper Out/" + gameVar.filename + "/" + "init/").mkdir(exist_ok=True)
savePath = str(Path.cwd()) + "/MafiaHelper Out/" + gameVar.filename + "/" + "init/"

initActionsFile = open(savePath + gameVar.filename + " actions template.txt",'w')
num_players = len(gameVar.categories)

initActionsFile.write("Night X")
gameVar.json_data["filename"] = gameVar.filename
gameVar.json_data["night"] = 0
gameVar.json_data["scheduled_actions"] = {}

gameVar.json_data["role_slots"] = gameVar.categories

for i in range(num_players):
    gameVar.json_data["players"][gameVar.players[i].player_name] = {}
    gameVar.json_data["players"][gameVar.players[i].player_name]["player_num"] = gameVar.players[i].player_num # is also just i, I know I know
    gameVar.json_data["players"][gameVar.players[i].player_name]["role"] = gameVar.players[i].role_name
    gameVar.json_data["players"][gameVar.players[i].player_name]["perpetuated"] = gameVar.players[i].perpetuated
    initActionsFile.write("\n" + str(i+1) + ". " + gameVar.players[i].player_name)

initActionsFile.close()
with open(savePath + gameVar.filename + " initial status.json",'w') as json_file:
    json.dump(gameVar.json_data, json_file, indent=4, default=json_default)