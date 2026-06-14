# Pure EL Events Module — simple pub/sub event system

def bus():
    return {"_handlers": {}}

def on(bus, event, handler):
    e = str(event)
    if not (e in bus["_handlers"]):
        bus["_handlers"][e] = []
    bus["_handlers"][e] = append(bus["_handlers"][e], handler)

def off(bus, event, handler):
    e = str(event)
    if e in bus["_handlers"]:
        new_list = []
        for h in bus["_handlers"][e]:
            if h != handler:
                new_list = append(new_list, h)
        bus["_handlers"][e] = new_list

def emit(bus, event, data=null):
    e = str(event)
    if e in bus["_handlers"]:
        for h in bus["_handlers"][e]:
            h(data)

def once(bus, event, handler):
    def _wrapper(data):
        off(bus, event, _wrapper)
        handler(data)
    on(bus, event, _wrapper)

def clear(bus, event=null):
    if event != null:
        bus["_handlers"][str(event)] = []
    else:
        bus["_handlers"] = {}

def listeners(bus, event):
    e = str(event)
    if e in bus["_handlers"]:
        return bus["_handlers"][e]
    return []
