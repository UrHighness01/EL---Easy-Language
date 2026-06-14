# Pure EL Profiler Module — simple performance profiling

def create():
    p = _Profiler()
    p._marks = {}
    return p

class _Profiler:
    def mark(name):
        self._marks[str(name)] = time_now()

    def elapsed(name):
        if name in self._marks:
            return time_now() - self._marks[name]
        return 0.0

    def reset():
        self._marks = {}

    def has(name):
        return name in self._marks

    def summary():
        now = time_now()
        lines = []
        append(lines, "Profile Summary:")
        for k in self._marks:
            t = now - self._marks[k]
            line = "  " + str(k) + ": " + str(round(t * 1000)) + "ms ago"
            append(lines, line)
        return join("\n", lines)
