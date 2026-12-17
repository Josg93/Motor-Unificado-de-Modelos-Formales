from .base import BaseModel


class PDAModel(BaseModel):
    """Autómata de Pila (PDA) para seguimiento de workflows y subprocesos."""

    def __init__(self, spec: dict):
        super().__init__(spec)
        self.alphabet = [e["id"] for e in spec.get("eventos", [])]
        self.stack_alphabet = spec.get("alfabeto_pila", [])
        self.q0 = spec["estado_inicial"]
        self.z0 = spec["simbolo_inicial_pila"]
        self.final_states = spec.get("estados_finales", {})

        self.transitions = {}
        for t in spec.get("transiciones_pda", []):
            key = (t["de"], t["evento"], t["tope_pila"])
            self.transitions[key] = (t["a"], t["apilar"])

        self.current_state = self.q0
        self.stack = [self.z0]

    def get_stack_top(self) -> str | None:
        return self.stack[-1] if self.stack else None

    def reset(self) -> None:
        self.current_state = self.q0
        self.stack = [self.z0]
        self.history = []

    def status_summary(self) -> str:
        top = self.get_stack_top()
        return f"PDA State: {self.current_state} | Stack top: {top} | Stack: {self.stack}"

    def step(self, event: str, **kwargs):
        if event not in self.alphabet:
            raise ValueError(f"Evento '{event}' no pertenece al alfabeto del recurso.")

        stack_top = self.get_stack_top()
        if stack_top is None:
            raise RuntimeError("Pila vacía sin símbolo base. Bloqueo del autómata.")

        key = (self.current_state, event, stack_top)
        if key not in self.transitions:
            raise ValueError(
                f"Transición no permitida para estado '{self.current_state}', evento '{event}', tope '{stack_top}'."
            )

        new_state, push_symbols = self.transitions[key]
        popped = self.stack.pop()
        for sym in reversed(push_symbols):
            self.stack.append(sym)

        prev_state = self.current_state
        self.current_state = new_state
        record = {
            "event": event,
            "from": prev_state,
            "to": new_state,
            "popped": popped,
            "pushed": push_symbols,
            "stack": self.stack.copy(),
        }
        self.history.append(record)
        return record

    def is_accepted(self) -> bool:
        success = self.final_states.get("exito", [])
        return (self.current_state in success) and (self.stack == [self.z0])

    def get_transition_function_description(self) -> list[str]:
        desc = []
        for (de, ev, top), (a, push) in self.transitions.items():
            desc.append(f"  • ({de}, evento: '{ev}', tope: '{top}') ➜ (estado: '{a}', apilar: {push})")
        return desc

    def get_available_transitions(self) -> list[str]:
        top = self.get_stack_top()
        if not top:
            return []
        avail = []
        for (de, ev, top_req), (a, push) in self.transitions.items():
            if de == self.current_state and top_req == top:
                avail.append(f"evento '{ev}' (tope '{top}') ➜ estado '{a}', apilar {push}")
        return avail

