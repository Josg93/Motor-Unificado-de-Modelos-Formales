from abc import ABC, abstractmethod


class BaseModel(ABC):
    """Interfaz base compartida por DFA, PDA y PetriNet."""

    def __init__(self, spec: dict):
        self.spec = spec
        self.history = []

    @abstractmethod
    def reset(self) -> None:
        """Reinicia el modelo a su estado o marcado inicial."""
        pass

    @abstractmethod
    def status_summary(self) -> str:
        """Devuelve un resumen legible del estado/marcado actual."""
        pass

    @abstractmethod
    def step(self, action_or_event: str, **kwargs):
        """Ejecuta un paso (evento o disparo de transición)."""
        pass

    @abstractmethod
    def is_accepted(self) -> bool:
        """Verifica si el modelo se encuentra en un estado o condición de aceptación/éxito."""
        pass
