# Pure EL Graph module
# Graph data structures and algorithms

def create_graph():
    graph = {}
    graph["nodes"] = {}
    graph["edges"] = {}
    return graph

def add_node(graph, node):
    if node not in keys(graph["nodes"]):
        graph["nodes"][node] = true
        graph["edges"][node] = []

def add_edge(graph, from_node, to_node, weight):
    add_node(graph, from_node)
    add_node(graph, to_node)

    edge = {}
    edge["to"] = to_node
    if weight is not null:
        edge["weight"] = weight
    else:
        edge["weight"] = 1

    graph["edges"][from_node] = append(graph["edges"][from_node], edge)

def add_undirected_edge(graph, node1, node2, weight):
    add_edge(graph, node1, node2, weight)
    add_edge(graph, node2, node1, weight)

def get_neighbors(graph, node):
    if node not in keys(graph["edges"]):
        return []

    neighbors = []
    edges = graph["edges"][node]
    i = 0
    while i < len(edges):
        neighbors = append(neighbors, edges[i]["to"])
        i = i + 1

    return neighbors

def has_node(graph, node):
    return node in keys(graph["nodes"])

def has_edge(graph, from_node, to_node):
    if from_node not in keys(graph["edges"]):
        return false

    edges = graph["edges"][from_node]
    i = 0
    while i < len(edges):
        if edges[i]["to"] == to_node:
            return true
        i = i + 1

    return false

def node_count(graph):
    return len(keys(graph["nodes"]))

def edge_count(graph):
    count = 0
    edge_keys = keys(graph["edges"])
    i = 0
    while i < len(edge_keys):
        count = count + len(graph["edges"][edge_keys[i]])
        i = i + 1
    return count

def bfs(graph, start):
    if not has_node(graph, start):
        return []

    visited = {}
    queue = [start]
    result = []

    visited[start] = true

    while len(queue) > 0:
        current = queue[0]
        queue = queue[1:]
        result = append(result, current)

        neighbors = get_neighbors(graph, current)
        i = 0
        while i < len(neighbors):
            neighbor = neighbors[i]
            if neighbor not in keys(visited):
                visited[neighbor] = true
                queue = append(queue, neighbor)
            i = i + 1

    return result

def dfs_helper(graph, node, visited, result):
    visited[node] = true
    result = append(result, node)

    neighbors = get_neighbors(graph, node)
    i = 0
    while i < len(neighbors):
        neighbor = neighbors[i]
        if neighbor not in keys(visited):
            result = dfs_helper(graph, neighbor, visited, result)
        i = i + 1

    return result

def dfs(graph, start):
    if not has_node(graph, start):
        return []

    visited = {}
    return dfs_helper(graph, start, visited, [])

def has_path(graph, start, end):
    if not has_node(graph, start) or not has_node(graph, end):
        return false

    visited = {}
    queue = [start]
    visited[start] = true

    while len(queue) > 0:
        current = queue[0]
        queue = queue[1:]

        if current == end:
            return true

        neighbors = get_neighbors(graph, current)
        i = 0
        while i < len(neighbors):
            neighbor = neighbors[i]
            if neighbor not in keys(visited):
                visited[neighbor] = true
                queue = append(queue, neighbor)
            i = i + 1

    return false

def shortest_path(graph, start, end):
    if not has_node(graph, start) or not has_node(graph, end):
        return null

    visited = {}
    queue = [start]
    parent = {}
    visited[start] = true
    parent[start] = null

    while len(queue) > 0:
        current = queue[0]
        queue = queue[1:]

        if current == end:
            path = []
            node = end
            while node != null:
                path = [node] + path
                node = parent[node]
            return path

        neighbors = get_neighbors(graph, current)
        i = 0
        while i < len(neighbors):
            neighbor = neighbors[i]
            if neighbor not in keys(visited):
                visited[neighbor] = true
                parent[neighbor] = current
                queue = append(queue, neighbor)
            i = i + 1

    return null

def dijkstra(graph, start, end):
    if not has_node(graph, start) or not has_node(graph, end):
        return null

    distances = {}
    parent = {}
    visited = {}

    node_keys = keys(graph["nodes"])
    i = 0
    while i < len(node_keys):
        node = node_keys[i]
        distances[node] = 999999
        parent[node] = null
        i = i + 1

    distances[start] = 0

    while true:
        min_node = null
        min_dist = 999999

        i = 0
        while i < len(node_keys):
            node = node_keys[i]
            if node not in keys(visited) and distances[node] < min_dist:
                min_dist = distances[node]
                min_node = node
            i = i + 1

        if min_node == null or min_dist == 999999:
            break

        current = min_node
        visited[current] = true

        if current == end:
            path = []
            node = end
            while node != null:
                path = [node] + path
                node = parent[node]

            result = {}
            result["path"] = path
            result["distance"] = distances[end]
            return result

        edges = graph["edges"][current]
        i = 0
        while i < len(edges):
            edge = edges[i]
            neighbor = edge["to"]

            if neighbor not in keys(visited):
                new_dist = distances[current] + edge["weight"]
                if new_dist < distances[neighbor]:
                    distances[neighbor] = new_dist
                    parent[neighbor] = current
            i = i + 1

    return null

def topological_sort_helper(graph, node, visited, stack):
    visited[node] = true

    neighbors = get_neighbors(graph, node)
    i = 0
    while i < len(neighbors):
        neighbor = neighbors[i]
        if neighbor not in keys(visited):
            stack = topological_sort_helper(graph, neighbor, visited, stack)
        i = i + 1

    stack = [node] + stack
    return stack

def topological_sort(graph):
    visited = {}
    stack = []

    node_keys = keys(graph["nodes"])
    i = 0
    while i < len(node_keys):
        node = node_keys[i]
        if node not in keys(visited):
            stack = topological_sort_helper(graph, node, visited, stack)
        i = i + 1

    return stack

def is_cyclic(graph):
    visited = {}

    def check_cycle(node, rec_stack):
        visited[node] = true
        rec_stack[node] = true

        neighbors = get_neighbors(graph, node)
        i = 0
        while i < len(neighbors):
            neighbor = neighbors[i]

            if neighbor not in keys(visited):
                new_stack = {}
                stack_keys = keys(rec_stack)
                j = 0
                while j < len(stack_keys):
                    key = stack_keys[j]
                    new_stack[key] = rec_stack[key]
                    j = j + 1

                if check_cycle(neighbor, new_stack):
                    return true
            elif neighbor in keys(rec_stack):
                return true

            i = i + 1

        return false

    node_keys = keys(graph["nodes"])
    i = 0
    while i < len(node_keys):
        node = node_keys[i]
        if node not in keys(visited):
            if check_cycle(node, {}):
                return true
        i = i + 1

    return false
