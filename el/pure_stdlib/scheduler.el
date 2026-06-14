# Pure EL Scheduler Module - simple task scheduling

def create():
    s = _Scheduler()
    s._tasks = []
    s._counter = 0
    return s

class _Scheduler:
    def add(fn, interval, repeat=true):
        self._counter = self._counter + 1
        task = {"id": self._counter, "fn": fn, "interval": float(interval), "repeat": bool(repeat), "last_run": time_now(), "enabled": true}
        self._tasks = append(self._tasks, task)
        return task["id"]

    def remove(task_id):
        new_tasks = []
        i = 0
        while i < len(self._tasks):
            if self._tasks[i]["id"] != task_id:
                new_tasks = append(new_tasks, self._tasks[i])
            i = i + 1
        self._tasks = new_tasks

    def tick():
        now = time_now()
        i = 0
        while i < len(self._tasks):
            t = self._tasks[i]
            if t["enabled"] and (now - t["last_run"]) >= t["interval"]:
                try:
                    t["fn"]()
                except e:
                    pass
                t["last_run"] = now
                if not t["repeat"]:
                    t["enabled"] = false
            i = i + 1

    def count():
        return len(self._tasks)

    def clear():
        self._tasks = []
