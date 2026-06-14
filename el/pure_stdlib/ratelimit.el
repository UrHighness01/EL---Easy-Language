# Pure EL Ratelimit Module — rate limiting utilities

def create(max_calls, period):
    rl = _RateLimiter()
    rl._max = int(max_calls)
    rl._period = float(period)
    rl._calls = []
    return rl

class _RateLimiter:
    def allow():
        now = time_now()
        cutoff = now - self._period
        new_calls = []
        i = 0
        while i < len(self._calls):
            if self._calls[i] >= cutoff:
                new_calls = append(new_calls, self._calls[i])
            i = i + 1
        self._calls = new_calls
        if len(self._calls) < self._max:
            self._calls = append(self._calls, now)
            return true
        return false

    def remaining():
        now = time_now()
        cutoff = now - self._period
        count = 0
        i = 0
        while i < len(self._calls):
            if self._calls[i] >= cutoff:
                count = count + 1
            i = i + 1
        return self._max - count

    def reset():
        self._calls = []

    def wait_time():
        if len(self._calls) < self._max:
            return 0.0
        return self._calls[0] + self._period - time_now()
