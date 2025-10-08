# Pure EL Tree module
# Binary Search Tree, AVL Tree, and Trie implementations

# Binary Search Tree Node
def bst_node(value):
    node = {}
    node["value"] = value
    node["left"] = null
    node["right"] = null
    return node

def bst_insert(root, value):
    if root == null:
        return bst_node(value)

    if value < root["value"]:
        root["left"] = bst_insert(root["left"], value)
    elif value > root["value"]:
        root["right"] = bst_insert(root["right"], value)

    return root

def bst_search(root, value):
    if root == null:
        return false

    if value == root["value"]:
        return true
    elif value < root["value"]:
        return bst_search(root["left"], value)
    else:
        return bst_search(root["right"], value)

def bst_min(root):
    if root == null:
        return null

    current = root
    while current["left"] != null:
        current = current["left"]

    return current["value"]

def bst_max(root):
    if root == null:
        return null

    current = root
    while current["right"] != null:
        current = current["right"]

    return current["value"]

def bst_height(root):
    if root == null:
        return 0

    left_height = bst_height(root["left"])
    right_height = bst_height(root["right"])

    if left_height > right_height:
        return left_height + 1
    else:
        return right_height + 1

def bst_inorder(root):
    if root == null:
        return []

    result = []
    result = bst_inorder(root["left"])
    result = append(result, root["value"])

    right_result = bst_inorder(root["right"])
    i = 0
    while i < len(right_result):
        result = append(result, right_result[i])
        i = i + 1

    return result

def bst_preorder(root):
    if root == null:
        return []

    result = [root["value"]]

    left_result = bst_preorder(root["left"])
    i = 0
    while i < len(left_result):
        result = append(result, left_result[i])
        i = i + 1

    right_result = bst_preorder(root["right"])
    i = 0
    while i < len(right_result):
        result = append(result, right_result[i])
        i = i + 1

    return result

def bst_postorder(root):
    if root == null:
        return []

    result = []

    left_result = bst_postorder(root["left"])
    i = 0
    while i < len(left_result):
        result = append(result, left_result[i])
        i = i + 1

    right_result = bst_postorder(root["right"])
    i = 0
    while i < len(right_result):
        result = append(result, right_result[i])
        i = i + 1

    result = append(result, root["value"])

    return result

# AVL Tree (self-balancing)
def avl_node(value):
    node = {}
    node["value"] = value
    node["left"] = null
    node["right"] = null
    node["height"] = 1
    return node

def avl_height(node):
    if node == null:
        return 0
    return node["height"]

def avl_balance_factor(node):
    if node == null:
        return 0
    return avl_height(node["left"]) - avl_height(node["right"])

def avl_update_height(node):
    if node == null:
        return

    left_h = avl_height(node["left"])
    right_h = avl_height(node["right"])

    if left_h > right_h:
        node["height"] = left_h + 1
    else:
        node["height"] = right_h + 1

def avl_rotate_right(y):
    x = y["left"]
    t2 = x["right"]

    x["right"] = y
    y["left"] = t2

    avl_update_height(y)
    avl_update_height(x)

    return x

def avl_rotate_left(x):
    y = x["right"]
    t2 = y["left"]

    y["left"] = x
    x["right"] = t2

    avl_update_height(x)
    avl_update_height(y)

    return y

def avl_insert(node, value):
    if node == null:
        return avl_node(value)

    if value < node["value"]:
        node["left"] = avl_insert(node["left"], value)
    elif value > node["value"]:
        node["right"] = avl_insert(node["right"], value)
    else:
        return node

    avl_update_height(node)

    balance = avl_balance_factor(node)

    if balance > 1 and value < node["left"]["value"]:
        return avl_rotate_right(node)

    if balance < -1 and value > node["right"]["value"]:
        return avl_rotate_left(node)

    if balance > 1 and value > node["left"]["value"]:
        node["left"] = avl_rotate_left(node["left"])
        return avl_rotate_right(node)

    if balance < -1 and value < node["right"]["value"]:
        node["right"] = avl_rotate_right(node["right"])
        return avl_rotate_left(node)

    return node

def avl_search(root, value):
    return bst_search(root, value)

def avl_inorder(root):
    return bst_inorder(root)

# Trie (Prefix Tree)
def trie_node():
    node = {}
    node["children"] = {}
    node["is_end"] = false
    return node

def trie_insert(root, word):
    current = root
    i = 0
    while i < len(word):
        char = word[i]

        if char not in keys(current["children"]):
            current["children"][char] = trie_node()

        current = current["children"][char]
        i = i + 1

    current["is_end"] = true

def trie_search(root, word):
    current = root
    i = 0
    while i < len(word):
        char = word[i]

        if char not in keys(current["children"]):
            return false

        current = current["children"][char]
        i = i + 1

    return current["is_end"]

def trie_starts_with(root, prefix):
    current = root
    i = 0
    while i < len(prefix):
        char = prefix[i]

        if char not in keys(current["children"]):
            return false

        current = current["children"][char]
        i = i + 1

    return true

def trie_collect_words(node, prefix, words):
    if node["is_end"]:
        words = append(words, prefix)

    child_keys = keys(node["children"])
    i = 0
    while i < len(child_keys):
        char = child_keys[i]
        child = node["children"][char]
        words = trie_collect_words(child, prefix + char, words)
        i = i + 1

    return words

def trie_autocomplete(root, prefix):
    current = root
    i = 0
    while i < len(prefix):
        char = prefix[i]

        if char not in keys(current["children"]):
            return []

        current = current["children"][char]
        i = i + 1

    return trie_collect_words(current, prefix, [])

def trie_count_words(root):
    count = 0
    if root["is_end"]:
        count = 1

    child_keys = keys(root["children"])
    i = 0
    while i < len(child_keys):
        char = child_keys[i]
        child = root["children"][char]
        count = count + trie_count_words(child)
        i = i + 1

    return count
