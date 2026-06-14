# Pure EL FSM Module - function state machine / generators

def range_gen(start, end, step=1):
    i = int(start)
    e = int(end)
    s = int(step)
    def _next():
        if i < e:
            return i
        return null
    return _next

def counter(start=0):
    _count = [int(start)]
    def _next():
        val = _count[0]
        _count[0] = _count[0] + 1
        return val
    return _next

def cycle(items):
    _idx = [0]
    def _next():
        val = items[_idx[0]]
        _idx[0] = (_idx[0] + 1) % len(items)
        return val
    return _next

def repeat(value, times=null):
    _count = [0]
    def _next():
        if times != null and _count[0] >= int(times):
            return null
        _count[0] = _count[0] + 1
        return value
    return _next
