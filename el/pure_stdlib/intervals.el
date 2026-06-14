# Pure EL Interval Module — interval/range data structure

def create(start, end):
    return {"start": float(start), "end": float(end)}

def contains(interval, value):
    return float(value) >= interval["start"] and float(value) <= interval["end"]

def overlaps(a, b):
    return a["start"] <= b["end"] and a["end"] >= b["start"]

def merge(a, b):
    return create(min(a["start"], b["start"]), max(a["end"], b["end"]))

def length(interval):
    return interval["end"] - interval["start"]

def midpoint(interval):
    return (interval["start"] + interval["end"]) / 2.0

def intersect(a, b):
    if not overlaps(a, b):
        return null
    return create(max(a["start"], b["start"]), min(a["end"], b["end"]))
