"""Pre-refactoring policy logic used in the comparison tests."""
def legacy_decide(mode, r):
    if mode == "Home":
        desired = {"light": r.motion and r.lux < 150, "fan": r.temperature >= 26, "alarm": False}
    elif mode == "Away":
        desired = {"light": False, "fan": r.temperature >= 30, "alarm": r.motion}
    elif mode == "Night":
        desired = {"light": r.motion and r.lux < 50, "fan": r.temperature >= 28, "alarm": False}
    else:
        raise ValueError("Unknown mode")
    desired["valve"] = not r.leak
    desired["alarm"] = desired["alarm"] or r.leak
    return desired
