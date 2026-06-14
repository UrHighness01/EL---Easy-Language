# Pure EL Metrics Module — simple counters, gauges, histograms

def create():
    return {"_counters": {}, "_gauges": {}, "_histograms": {}}

def inc(m, name, value=1):
    n = str(name)
    if n in m["_counters"]:
        m["_counters"][n] = m["_counters"][n] + int(value)
    else:
        m["_counters"][n] = int(value)

def counter(m, name):
    n = str(name)
    if n in m["_counters"]:
        return m["_counters"][n]
    return 0

def gauge_set(m, name, value):
    m["_gauges"][str(name)] = float(value)

def gauge(m, name):
    n = str(name)
    if n in m["_gauges"]:
        return m["_gauges"][n]
    return 0.0

def observe(m, name, value):
    n = str(name)
    v = float(value)
    if n in m["_histograms"]:
        h = m["_histograms"][n]
        h["count"] = h["count"] + 1
        h["sum"] = h["sum"] + v
        if v < h["min"]:
            h["min"] = v
        if v > h["max"]:
            h["max"] = v
    else:
        m["_histograms"][n] = {"count": 1, "sum": v, "min": v, "max": v}

def histogram(m, name):
    n = str(name)
    if n in m["_histograms"]:
        return m["_histograms"][n]
    return {"count": 0, "sum": 0.0, "min": 0.0, "max": 0.0}

def counters_list(m):
    return m["_counters"]

def gauges_list(m):
    return m["_gauges"]

def histograms_list(m):
    return m["_histograms"]

def reset(m):
    m["_counters"] = {}
    m["_gauges"] = {}
    m["_histograms"] = {}
