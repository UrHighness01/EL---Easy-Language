# Pure EL Stopwatch/Timer Module
# Simple performance timing without Python FFI

class _Stopwatch:
    def start():
        self._start = time_now()
        self._running = true
        return self

    def stop():
        if self._running:
            self._elapsed = self._elapsed + (time_now() - self._start)
            self._running = false
        return self._elapsed

    def reset():
        self._start = 0
        self._elapsed = 0
        self._running = false

    def restart():
        self.reset()
        self.start()
        return self

    def elapsed():
        if self._running:
            return self._elapsed + (time_now() - self._start)
        return self._elapsed

    def __str__():
        return str(self.elapsed()) + "s"

    @property
    def running():
        return self._running

def stopwatch():
    sw = _Stopwatch()
    sw._start = 0
    sw._elapsed = 0
    sw._running = false
    return sw
