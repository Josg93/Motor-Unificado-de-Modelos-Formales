from .base import BaseModel


class DFAModel(BaseModel):
    """Autómata Finito Determinista (DFA) para modelado de procesos."""

    def __init__(self, spec: dict):
        super().__init__(spec)
        self.alphabet = [e["id"] for e in spec.get("eventos", [])]
        self.q0 = spec["estado_inicial"]
        
        success = spec.get("estados_finales", {}).get("exito", [])
        failure = spec.get("estados_finales", {}).get("falla", [])
        self.success_states = success
        self.failure_states = failure
        self.final_states = success + failure

        self.transitions = {}
        for t in spec.get("transiciones", []):
            self.transitions.setdefault(t["de"], {})[t["evento"]] = t["a"]

        self.current_state = self.q0

    def reset(self) -> None:
        self.current_state = self.q0
        self.history = []

    def status_summary(self) -> str:
        return f"DFA State: {self.current_state} (Accepted: {self.is_accepted()})"

    def step(self, event: str, **kwargs):
        if event not in self.alphabet:
            raise ValueError(f"Evento '{event}' no pertenece al alfabeto.")

        state_transitions = self.transitions.get(self.current_state, {})
        if event in state_transitions:
            prev = self.current_state
            self.current_state = state_transitions[event]
            record = {"event": event, "from": prev, "to": self.current_state}
            self.history.append(record)
            return record
        else:
            raise ValueError(f"Transición no definida para evento '{event}' en estado '{self.current_state}'.")

    def is_accepted(self) -> bool:
        return self.current_state in self.success_states

    def get_transition_function_description(self) -> list[str]:
        desc = []
        for de, events in self.transitions.items():
            for ev, a in events.items():
                desc.append(f"  • {de} --[{ev}]--> {a}")
        return desc

    def get_available_transitions(self) -> list[str]:
        state_transitions = self.transitions.get(self.current_state, {})
        return [f"evento '{ev}' ➜ estado '{a}'" for ev, a in state_transitions.items()]

