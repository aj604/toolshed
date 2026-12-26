"""The panel's side of kiln: one JSON request per line in, one reply per line out."""
import json
import os
import sys

from kiln import recipes, runner


def do_list(folder, request):
    found = []
    for name in recipes.names(folder):
        found.append({"name": name, "title": recipes.load(recipes.path_of(folder, name)).get("title", name)})
    return {"recipes": found}


def do_fire(folder, request):
    return {"code": runner.fire(recipes.path_of(folder, request.get("recipe")))}


def do_log(folder, request):
    path = runner.log_of(recipes.path_of(folder, request.get("recipe")))
    if not os.path.exists(path):
        return {"text": ""}
    with open(path) as fh:
        return {"text": fh.read()}


def do_set(folder, request):
    path = recipes.path_of(folder, request.get("recipe"))
    recipe = recipes.load(path)
    if request.get("setting") not in recipe.get("settings", {}):
        raise recipes.Refused(f"no setting {request.get('setting')}")
    recipe["settings"][request["setting"]] = request.get("value")
    recipes.save(path, recipe)
    return {}


REQUESTS = {"list": do_list, "fire": do_fire, "log": do_log, "set": do_set}


def handle(folder, request):
    """The reply to one request."""
    act = REQUESTS.get(request.get("do"))
    if act is None:
        return {"ok": False, "error": f"unknown request {request.get('do')}"}
    try:
        return {"ok": True, **act(folder, request)}
    except recipes.Refused as refused:
        return {"ok": False, "error": str(refused)}


def serve(folder):
    for line in sys.stdin:
        if line.strip():
            print(json.dumps(handle(folder, json.loads(line))), flush=True)
    return 0
