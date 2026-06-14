# Pure EL Metric Collector Module — simple metrics/counters

def create():
    c = _Metrics()
    c._counters = {}
    c._gauges = {}
    c._histograms = {}
    return c

class _Metrics:
    def inc(name, value=1):
        n = str(name)
        if n in self._counters:
            self._counters[n] = self._counters[n] + int(value)
        else:
            self._counters[n] = int(value)

    def counter(name):
        n = str(name)
        if n in self._counters:
            return self._counters[n]
        return 0

    def gauge_set(name, value):
        self._gauges[str(name)] = float(value)

    def gauge(name):
        n = str(name)
        if n in self._gauges:
            return self._gauges[n]
        return 0.0

    def observe(name, value):
        n = str(name)
        v = float(value)
        if n in self._histograms:
            h = self._histograms[n]
            h["count"] = h["count"] + 1
            h["sum"] = h["sum"] + v
            if v < h["min"]:
                h["min"] = v
            if v > h["max"]:
                h["max"] = v
        else:
            self._histograms[n] = {"count": 1, "sum": v, "min": v, "max": v, "name": n}

    def histogram(name):
        n = str(name)
        if n in self._histograms:
            return self._histograms[n]
        return {"count": 0, "sum": 0.0, "min": 0.0, "max": 0.0}

    def counters():
        return self._counters

    def gauges():
        return self._gauges

    def histograms():
        return self._histograms

    def reset():
        self._counters = {}
        self._gauges = {}
        self._histograms = {}
