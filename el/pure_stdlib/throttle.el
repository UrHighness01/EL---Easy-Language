# Pure EL Throttle Module — throttle/debounce utilities

def throttle(fn, min_interval):
    st = {}
    st["last_call"] = 0.0
    def _throttled(*args):
        now = time_now()
        if now - st["last_call"] >= float(min_interval):
            st["last_call"] = now
            return fn(*args)
        return null
    return _throttled

def debounce(fn, delay):
    st = {}
    st["timer"] = null
    def _debounced(*args):
        st["timer"] = time_now()
        st["fn"] = fn
        st["args"] = args
        return null
    return _debounced

def rate_limit(fn, max_calls, period):
    st = {}
    st["calls"] = []
    def _limited(*args):
        now = time_now()
        cutoff = now - float(period)
        new_calls = []
        i = 0
        while i < len(st["calls"]):
            if st["calls"][i] >= cutoff:
                new_calls = append(new_calls, st["calls"][i])
            i = i + 1
        st["calls"] = new_calls
        if len(st["calls"]) < int(max_calls):
            st["calls"] = append(st["calls"], now)
            return fn(*args)
        return null
    return _limited
