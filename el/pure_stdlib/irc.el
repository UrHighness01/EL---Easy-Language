# Pure EL IRC Module - IRC message parsing

def parse_message(line):
    s = str(line)
    result = {"prefix": null, "command": "", "params": [], "trailing": null}
    pos = 0
    if len(s) > 0 and s[0] == ":":
        end = find(s, " ")
        if end > 0:
            result["prefix"] = s[1:end]
            pos = end + 1
    rest = s[pos:]
    sp = find(rest, " ")
    if sp > 0:
        result["command"] = rest[0:sp]
        rest = rest[sp + 1:]
    else:
        result["command"] = rest
        return result
    if len(rest) > 0 and rest[0] == ":":
        result["trailing"] = rest[1:]
        return result
    colon = find(rest, " :")
    if colon >= 0:
        before = rest[0:colon]
        result["trailing"] = rest[colon + 2:]
        if before != "":
            result["params"] = split(before, " ")
    else:
        result["params"] = split(rest, " ")
    return result

def join_channel(channel):
    return "JOIN " + str(channel)

def privmsg(target, msg):
    return "PRIVMSG " + str(target) + " :" + str(msg)

def nick(name):
    return "NICK " + str(name)

def user(username, realname):
    return "USER " + str(username) + " 0 * :" + str(realname)

def pong(server):
    return "PONG :" + str(server)

def quit(reason="Leaving"):
    return "QUIT :" + str(reason)

def ping():
    return "PING"

def notice(target, msg):
    return "NOTICE " + str(target) + " :" + str(msg)

def kick(channel, user, reason=""):
    if reason == "":
        return "KICK " + str(channel) + " " + str(user)
    return "KICK " + str(channel) + " " + str(user) + " :" + str(reason)

def mode(channel, modes, targets=null):
    if targets == null:
        return "MODE " + str(channel) + " " + str(modes)
    return "MODE " + str(channel) + " " + str(modes) + " " + str(targets)

def topic(channel, new_topic=null):
    if new_topic == null:
        return "TOPIC " + str(channel)
    return "TOPIC " + str(channel) + " :" + str(new_topic)
