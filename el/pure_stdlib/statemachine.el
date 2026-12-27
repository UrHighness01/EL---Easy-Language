# Pure EL State Machine Module - finite state machines

def create(states, initial, transitions):
    sm = _StateMachine()
    sm._states = states
    sm._current = str(initial)
    sm._initial = str(initial)
    sm._transitions = transitions
    sm._history = []
    sm._on_entry = {}
    sm._on_exit = {}
    return sm

class _StateMachine:
    def current():
        return self._current

    def transition(event):
        state = self._current
        if state in self._transitions:
            t = self._transitions[state]
            if event in t:
                next_state = t[event]
                self._history = append(self._history, [state, event, next_state])
                if state in self._on_exit:
                    self._on_exit[state](event, next_state)
                self._current = next_state
                if next_state in self._on_entry:
                    self._on_entry[next_state](event, state)
                return true
        return false

    def can(event):
        state = self._current
        if state in self._transitions:
            t = self._transitions[state]
            return event in t
        return false

    def history():
        return self._history

    def on_entry(state, fn):
        self._on_entry[str(state)] = fn

    def on_exit(state, fn):
        self._on_exit[str(state)] = fn

    def states():
        return self._states

    def reset():
        self._current = self._initial

    def is_state(name):
        return self._current == str(name)

def make_transition(transitions, from_state, event, to_state):
    if not (from_state in transitions):
        transitions[from_state] = {}
    transitions[from_state][event] = to_state
    return transitions
