from .base import BaseModel


class PetriNetModel(BaseModel):
    """Red de Petri de eventos discretos con matrices de incidencia y diagnóstico."""

    def __init__(self, spec: dict):
        super().__init__(spec)
        self.proceso = spec.get("proceso", "Proceso_Sin_Nombre")
        self.version = spec.get("version", "1.0")
        self.descripcion = spec.get("descripcion", "")

        self.places = {}
        self.place_names = []
        self.initial_marking = []
        for p in spec.get("lugares", []):
            pid = p["id"]
            self.places[pid] = p
            self.place_names.append(pid)
            self.initial_marking.append(p.get("tokens_iniciales", 0))

        self.transitions = {}
        self.transition_names = []
        for t in spec.get("transiciones", []):
            tid = t["id"]
            self.transitions[tid] = t
            self.transition_names.append(tid)

        self.num_p = len(self.place_names)
        self.num_t = len(self.transition_names)
        self.p_idx = {name: i for i, name in enumerate(self.place_names)}
        self.t_idx = {name: j for j, name in enumerate(self.transition_names)}

        self.I_minus = [[0] * self.num_t for _ in range(self.num_p)]
        self.I_plus = [[0] * self.num_t for _ in range(self.num_p)]

        for arco in spec.get("arcos", []):
            orig = arco["de"]
            dest = arco["a"]
            peso = arco.get("peso", 1)

            if orig in self.p_idx and dest in self.t_idx:
                self.I_minus[self.p_idx[orig]][self.t_idx[dest]] += peso
            elif orig in self.t_idx and dest in self.p_idx:
                self.I_plus[self.p_idx[dest]][self.t_idx[orig]] += peso

        self.C = [
            [self.I_plus[p][t] - self.I_minus[p][t] for t in range(self.num_t)]
            for p in range(self.num_p)
        ]

        self.M = list(self.initial_marking)
        self.sim_time = 0.0

        # Identificar lugares sumidero automáticamente
        self.sink_places = []
        for pid in self.place_names:
            p_meta = self.places[pid]
            is_explicit_sink = p_meta.get("tipo") in ["sumidero", "final"] or p_meta.get("final", False) or pid == "p_fin"
            p_idx_val = self.p_idx[pid]
            has_output_arcs = any(self.I_minus[p_idx_val][t] > 0 for t in range(self.num_t))
            if is_explicit_sink or (not has_output_arcs and pid != self.place_names[0] and self.initial_marking[p_idx_val] == 0):
                self.sink_places.append(pid)
        if not self.sink_places and "p_fin" in self.place_names:
            self.sink_places.append("p_fin")

    def reset(self) -> None:
        self.M = list(self.initial_marking)
        self.history = []
        self.sim_time = 0.0

    def status_summary(self) -> str:
        marking = self.get_marking_dict()
        return f"PetriNet Marking: {marking} | Time: {self.sim_time:.1f}m"

    def is_enabled(self, tid: str) -> bool:
        if tid not in self.t_idx:
            return False
        t = self.t_idx[tid]
        for p in range(self.num_p):
            if self.M[p] < self.I_minus[p][t]:
                return False
        return True

    def get_enabled_transitions(self) -> list[str]:
        return [tid for tid in self.transition_names if self.is_enabled(tid)]

    def step(self, action_or_event: str, actual_duration: float = None, waiting_time: float = 0.0, **kwargs):
        """
        Dispara una transición ya sea por su ID ('tid') o por su 'trigger',
        buscando primero entre las transiciones actualmente habilitadas (Mk).
        """
        tid = action_or_event
        if tid not in self.t_idx:
            enabled_tids = self.get_enabled_transitions()
            matching = [
                t_id for t_id in enabled_tids
                if self.transitions[t_id].get("trigger") == action_or_event
            ]
            if len(matching) == 1:
                tid = matching[0]
            elif len(matching) == 0:
                exists_in_net = [
                    t_id for t_id in self.transition_names
                    if self.transitions[t_id].get("trigger") == action_or_event
                ]
                if exists_in_net:
                    raise ValueError(f"Incoherencia/anomalía en el marcado actual: El trigger '{action_or_event}' existe en la red pero ninguna transición está habilitada en el marcado actual {self.get_marking_dict()}.")
                else:
                    raise ValueError(f"Trigger o Transición '{action_or_event}' no encontrada o no habilitada.")
            else:
                raise RuntimeError(f"Ambigüedad: múltiples transiciones habilitadas para el trigger '{action_or_event}': {matching}")

        if not self.is_enabled(tid):
            raise ValueError(f"Transición '{tid}' no está habilitada en el marcado actual.")

        t = self.t_idx[tid]
        t_meta = self.transitions[tid]
        nominal_duration = t_meta.get("duracion_nominal", 0)
        duration = actual_duration if actual_duration is not None else nominal_duration

        prev_M = list(self.M)
        for p in range(self.num_p):
            self.M[p] += self.C[p][t]

        start_time = self.sim_time + waiting_time
        end_time = start_time + duration
        self.sim_time = end_time

        step_record = {
            "step": len(self.history) + 1,
            "transition": tid,
            "nombre": t_meta.get("nombre", tid),
            "trigger": t_meta.get("trigger", "ε"),
            "prev_M": prev_M,
            "new_M": list(self.M),
            "waiting_time": waiting_time,
            "duration": duration,
            "nominal_duration": nominal_duration,
            "start_time": start_time,
            "end_time": end_time,
        }
        self.history.append(step_record)
        return step_record

    def get_marking_dict(self) -> dict:
        return {p: self.M[self.p_idx[p]] for p in self.place_names if self.M[self.p_idx[p]] > 0}

    def is_accepted(self) -> bool:
        marking_dict = self.get_marking_dict()
        if self.sink_places:
            return any(marking_dict.get(sp, 0) > 0 for sp in self.sink_places)
        return marking_dict.get("p_fin", 0) > 0

    def analyze_properties(self, max_states: int = 1000) -> dict:
        """
        Verificación formal básica (Sesión 12-A):
        - Espacio de estados alcanzables desde M0 (BFS).
        - Detección de deadlocks.
        - Transiciones muertas (nunca habilitadas en el espacio explorado).
        - Acotamiento y seguridad (k-acotada / 1-safe).
        - Soundness básico (fuente única, sumidero único, alcanzabilidad de éxito).
        """
        visited = set()
        queue = [tuple(self.initial_marking)]
        visited.add(tuple(self.initial_marking))
        
        transition_enabled_count = {tid: 0 for tid in self.transition_names}
        deadlock_markings = []
        max_tokens_found = max(self.initial_marking) if self.initial_marking else 0
        limit_exceeded = False

        def get_enabled_in_marking(m_vec):
            enabled = []
            for tid in self.transition_names:
                t = self.t_idx[tid]
                is_en = True
                for p in range(self.num_p):
                    if m_vec[p] < self.I_minus[p][t]:
                        is_en = False
                        break
                if is_en:
                    enabled.append(tid)
            return enabled

        idx = 0
        while idx < len(queue):
            current_m = queue[idx]
            idx += 1
            
            if len(visited) >= max_states and idx < len(queue):
                limit_exceeded = True
                break
                
            enabled_tids = get_enabled_in_marking(current_m)
            for tid in enabled_tids:
                transition_enabled_count[tid] += 1
                
            if not enabled_tids:
                is_sink_marking = False
                for sp in self.sink_places:
                    if current_m[self.p_idx[sp]] > 0:
                        is_sink_marking = True
                        break
                if not is_sink_marking:
                    deadlock_markings.append(list(current_m))
            
            for tid in enabled_tids:
                t = self.t_idx[tid]
                next_m = list(current_m)
                for p in range(self.num_p):
                    next_m[p] += self.C[p][t]
                next_tuple = tuple(next_m)
                
                max_tokens_found = max(max_tokens_found, max(next_m))
                
                if next_tuple not in visited:
                    if len(visited) < max_states:
                        visited.add(next_tuple)
                        queue.append(next_tuple)
                    else:
                        limit_exceeded = True

        dead_transitions = [tid for tid, count in transition_enabled_count.items() if count == 0]
        is_1_safe = max_tokens_found <= 1
        is_bounded = not limit_exceeded or len(visited) <= max_states

        source_places = []
        for pid in self.place_names:
            p_idx_val = self.p_idx[pid]
            has_input = any(self.I_plus[p_idx_val][t] > 0 for t in range(self.num_t))
            initial = self.initial_marking[p_idx_val]
            if initial > 0 and not has_input:
                source_places.append(pid)

        sink_reached = any(
            any(m[self.p_idx[sp]] > 0 for sp in self.sink_places)
            for m in visited
        )
        
        soundness_ok = (len(source_places) == 1) and (len(self.sink_places) == 1) and sink_reached and (len(deadlock_markings) == 0)

        return {
            "total_states_explored": len(visited),
            "limit_exceeded": limit_exceeded,
            "max_tokens": max_tokens_found,
            "is_1_safe": is_1_safe,
            "is_bounded": is_bounded,
            "deadlocks": deadlock_markings,
            "dead_transitions": dead_transitions,
            "source_places": source_places,
            "sink_places": self.sink_places,
            "soundness_verified": soundness_ok
        }

    def get_transition_function_description(self) -> list[str]:
        desc = []
        for tid, t in self.transitions.items():
            trigger = t.get("trigger", "N/A")
            nombre = t.get("nombre", tid)
            inputs = [p for p in self.place_names if self.I_minus[self.p_idx[p]][self.t_idx[tid]] > 0]
            outputs = [p for p in self.place_names if self.I_plus[self.p_idx[p]][self.t_idx[tid]] > 0]
            desc.append(f"  • [{tid}] '{nombre}' (trigger: '{trigger}'): Entradas {inputs} ➜ Salidas {outputs}")
        return desc

    def get_available_transitions(self) -> list[str]:
        enabled = self.get_enabled_transitions()
        avail = []
        for tid in enabled:
            t = self.transitions[tid]
            trigger = t.get("trigger", tid)
            nombre = t.get("nombre", tid)
            avail.append(f"trigger '{trigger}' (transición '{tid}': {nombre})")
        return avail


    def diagnose_trace(self) -> dict:
        total_time = self.sim_time
        total_nominal = sum(step["nominal_duration"] for step in self.history)
        total_waiting = sum(step["waiting_time"] for step in self.history)

        diagnosticos = []
        for step in self.history:
            tid = step["transition"]
            wait = step["waiting_time"]
            duration = step["duration"]
            nominal = step["nominal_duration"]

            if wait > 0:
                diagnosticos.append({
                    "etapa": step["nombre"],
                    "tipo": "Fricción por Recursos",
                    "demora": f"{wait:.1f} min",
                    "detalle": "Espera en cola por recurso no disponible."
                })
            if "rechazar" in tid or "defect" in tid or "retrabajo" in tid:
                diagnosticos.append({
                    "etapa": step["nombre"],
                    "tipo": "Calidad de Insumo Defectuosa",
                    "demora": f"{duration + nominal:.1f} min",
                    "detalle": "Pieza rechazada y derivada a retrabajo."
                })
            if duration > nominal:
                diagnosticos.append({
                    "etapa": step["nombre"],
                    "tipo": "Variabilidad Operativa",
                    "demora": f"{duration - nominal:.1f} min",
                    "detalle": "Duración superior al valor nominal."
                })

        return {
            "total_time": total_time,
            "total_nominal": total_nominal,
            "total_waiting": total_waiting,
            "diagnosticos": diagnosticos
        }
