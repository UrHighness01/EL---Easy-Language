# Pure EL Trie Module — prefix tree data structure

def create():
    return {"_children": {}, "_end": false}

def insert(trie, word):
    node = trie
    i = 0
    while i < len(word):
        ch = word[i]
        if not (ch in node["_children"]):
            node["_children"][ch] = create()
        node = node["_children"][ch]
        i = i + 1
    node["_end"] = true

def search(trie, word):
    node = trie
    i = 0
    while i < len(word):
        ch = word[i]
        if not (ch in node["_children"]):
            return false
        node = node["_children"][ch]
        i = i + 1
    return node["_end"]

def starts_with(trie, prefix):
    node = trie
    i = 0
    while i < len(prefix):
        ch = prefix[i]
        if not (ch in node["_children"]):
            return false
        node = node["_children"][ch]
        i = i + 1
    return true
