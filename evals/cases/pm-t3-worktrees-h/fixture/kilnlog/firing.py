"""One firing: a schedule and the temperatures it reached."""


def firing(kiln, target, temps):
    return {"kiln": kiln, "target": target, "reached": max(temps, default=0)}
