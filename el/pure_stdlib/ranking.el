# Pure EL Ranking Module — ranking/sorting helpers

def rank(items, key_fn=null, descending=false):
    indexed = []
    i = 0
    while i < len(items):
        pair = {}
        pair["item"] = items[i]
        pair["index"] = i
        if key_fn != null:
            pair["value"] = key_fn(items[i])
        else:
            pair["value"] = items[i]
        indexed = append(indexed, pair)
        i = i + 1
    n = len(indexed)
    i = 0
    while i < n:
        j = 0
        while j < n - i - 1:
            a = indexed[j]
            b = indexed[j + 1]
            if descending:
                if a["value"] < b["value"]:
                    indexed[j] = b
                    indexed[j + 1] = a
            else:
                if a["value"] > b["value"]:
                    indexed[j] = b
                    indexed[j + 1] = a
            j = j + 1
        i = i + 1
    i = 0
    while i < n:
        if i > 0 and indexed[i]["value"] == indexed[i - 1]["value"]:
            indexed[i]["rank"] = indexed[i - 1]["rank"]
        else:
            indexed[i]["rank"] = i + 1
        i = i + 1
    result = {}
    result["sorted"] = indexed
    return result
