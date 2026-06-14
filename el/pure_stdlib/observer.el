# Pure EL Observer Module
# Simple observer/subscription pattern without Python FFI

def create():
    obs = _Observable()
    obs._subscribers = []
    return obs

class _Observable:
    def subscribe(fn):
        self._subscribers = append(self._subscribers, fn)

    def unsubscribe(fn):
        new_list = []
        i = 0
        while i < len(self._subscribers):
            if self._subscribers[i] != fn:
                new_list = append(new_list, self._subscribers[i])
            i = i + 1
        self._subscribers = new_list

    def notify(data=null):
        i = 0
        while i < len(self._subscribers):
            try:
                self._subscribers[i](data)
            except e:
                pass
            i = i + 1

    def count():
        return len(self._subscribers)

    def clear():
        self._subscribers = []

def observe(obj, key, callback):
    _registry = {}
    if not "_observers" in obj:
        obj["_observers"] = {}
    if not key in obj["_observers"]:
        obj["_observers"][key] = []
    obj["_observers"][key] = append(obj["_observers"][key], callback)

def unobserve(obj, key, callback):
    if "_observers" in obj and key in obj["_observers"][key]:
        new_list = []
        i = 0
        while i < len(obj["_observers"][key]):
            if obj["_observers"][key][i] != callback:
                new_list = append(new_list, obj["_observers"][key][i])
            i = i + 1
        obj["_observers"][key] = new_list
