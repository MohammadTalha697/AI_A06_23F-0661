from flask import Flask, render_template, redirect, request, session
from logic import WumpusWorld
import json
import os

app = Flask(__name__)
app.secret_key = "wumpus_secret_key_2026"

# We store world state in memory dict keyed by session id
worlds = {}


def get_world():
    sid = session.get("sid")
    if sid and sid in worlds:
        return worlds[sid]
    return None


def new_world(size=4):
    import uuid
    sid = str(uuid.uuid4())
    session["sid"] = sid
    worlds[sid] = WumpusWorld(size)
    return worlds[sid]


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        size = int(request.form.get("size", 4))
        size = max(2, min(8, size))
        world = new_world(size)
    else:
        world = get_world()
        if world is None:
            world = new_world(4)

    percepts = world.get_percepts(*world.agent_pos)

    return render_template(
        "index.html",
        size=world.size,
        agent=world.agent_pos,
        percepts=percepts,
        safe=list(world.safe),
        visited=list(world.visited),
        danger=list(world.danger),
        steps=world.inference_steps,
        game_over=world.game_over,
        status_msg=world.status_msg,
        pits=world.pits if world.game_over else [],
        wumpus=world.wumpus if world.game_over else None,
    )


@app.route("/move/<direction>")
def move(direction):
    world = get_world()
    if world:
        world.move_agent(direction)
    return redirect("/")


if __name__ == "__main__":
    app.run(debug=True)