# Pure EL Graph Algorithms — BFS, DFS, topological sort

def bfs(graph, start):
    visited = {}
    result = []
    q = [start]
    visited[start] = true
    while len(q) > 0:
        node = q[0]
        q = q[1:]
        result = append(result, node)
        if node in graph:
            neighbors = graph[node]
            i = 0
            while i < len(neighbors):
                n = neighbors[i]
                if not (n in visited):
                    visited[n] = true
                    q = append(q, n)
                i = i + 1
    return result

def dfs(graph, start):
    visited = {}
    result = []
    st = [start]
    while len(st) > 0:
        node = st[len(st) - 1]
        st = st[0:len(st) - 1]
        if not (node in visited):
            visited[node] = true
            result = append(result, node)
            if node in graph:
                neighbors = graph[node]
                i = len(neighbors) - 1
                while i >= 0:
                    st = append(st, neighbors[i])
                    i = i - 1
    return result

def topological_sort(graph):
    visited = {}
    result = []
    for k in graph:
        if not (k in visited):
            st = [k]
            while len(st) > 0:
                node = st[len(st) - 1]
                if node in visited:
                    st = st[0:len(st) - 1]
                    result = append(result, node)
                else:
                    visited[node] = "pending"
                    if node in graph:
                        neighbors = graph[node]
                        i = 0
                        while i < len(neighbors):
                            n = neighbors[i]
                            if not (n in visited):
                                st = append(st, n)
                            i = i + 1
                    if st[len(st) - 1] == node:
                        visited[node] = true
                        st = st[0:len(st) - 1]
                        result = append(result, node)
    rev = []
    i = len(result) - 1
    while i >= 0:
        rev = append(rev, result[i])
        i = i - 1
    return rev
