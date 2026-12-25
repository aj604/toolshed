"""Running a recipe's commands."""
import os
import re
import subprocess

from kiln import recipes


def fill(command, settings):
    """`command` with each {name} replaced by that setting. A name with no setting raises KeyError."""
    return re.sub(r"\{(\w+)\}", lambda m: str(settings[m.group(1)]), command)


def log_of(path):
    return os.path.splitext(path)[0] + ".log"


def run(command, path):
    """Run one command in the folder of the recipe at `path`, adding its output to the recipe's log."""
    with open(log_of(path), "a") as log:
        return subprocess.run(command, shell=True, cwd=os.path.dirname(path) or ".", stdout=log, stderr=subprocess.STDOUT).returncode


def fire(path):
    """Run the whole recipe. Returns the exit code of the first command that fails, or 0."""
    recipe = recipes.load(path)
    hooks = recipe.get("hooks", {})
    for command in [hooks.get("before"), *recipe["steps"], hooks.get("after")]:
        if command:
            code = run(fill(command, recipe.get("settings", {})), path)
            if code:
                return code
    return 0
