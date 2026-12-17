from pathlib import Path
import yaml
from models.base import BaseModel
from models.dfa import DFAModel
from models.pda import PDAModel
from models.petri import PetriNetModel


class SpecValidationError(Exception):
    """Error lanzado cuando el YAML no es válido o no corresponde a un modelo soportado."""


def load_yaml_spec(filepath: str | Path) -> dict:
    raw_path = Path(filepath)
    base_dir = Path(__file__).resolve().parent

    candidates = [
        raw_path,
        Path("specs") / raw_path,
        base_dir / raw_path,
        base_dir / "specs" / raw_path,
    ]

    found_path = None
    for candidate in candidates:
        if candidate.exists() and candidate.is_file():
            found_path = candidate
            break

    if found_path is None:
        checked = "\n  - ".join(str(c.resolve()) for c in candidates)
        raise FileNotFoundError(
            f"No se encontró el archivo YAML '{filepath}'. Rutas revisadas:\n  - {checked}"
        )

    with found_path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    if not isinstance(data, dict):
        raise SpecValidationError("La raíz del archivo YAML debe ser un diccionario/mapeo.")

    return data


def detect_model_type(spec: dict) -> str:
    """
    Detecta si la especificación corresponde a 'dfa', 'pda' o 'petri'.
    """
    explicit = spec.get("formalismo") or spec.get("modelo") or spec.get("tipo")
    if explicit:
        normalized = str(explicit).strip().lower()
        aliases = {
            "dfa": "dfa",
            "afd": "dfa",
            "maquina_de_pintura": "dfa",
            "pda": "pda",
            "apd": "pda",
            "estacion_con_subprocesos": "pda",
            "petri": "petri",
            "rdp": "petri",
            "red_petri": "petri",
        }
        if normalized in aliases:
            return aliases[normalized]

    if "transiciones_pda" in spec or "simbolo_inicial_pila" in spec:
        return "pda"
    if "lugares" in spec and "arcos" in spec:
        return "petri"
    if "transiciones" in spec and "estado_inicial" in spec:
        return "dfa"

    raise SpecValidationError(
        "No se pudo determinar el tipo de modelo (DFA, PDA o Red de Petri) a partir del YAML."
    )


def validate_spec(spec: dict, model_type: str) -> dict:
    if model_type == "dfa":
        required = ["estado_inicial", "estados_finales", "eventos", "transiciones"]
        _check_keys(spec, required, "DFA")
        if not isinstance(spec["eventos"], list) or not spec["eventos"]:
            raise SpecValidationError("DFA: 'eventos' debe ser una lista no vacía.")
        if not isinstance(spec["transiciones"], list):
            raise SpecValidationError("DFA: 'transiciones' debe ser una lista.")

    elif model_type == "pda":
        required = [
            "estado_inicial",
            "simbolo_inicial_pila",
            "alfabeto_pila",
            "estados_finales",
            "eventos",
            "transiciones_pda",
        ]
        _check_keys(spec, required, "PDA")
        if spec["simbolo_inicial_pila"] not in spec["alfabeto_pila"]:
            raise SpecValidationError(
                "PDA: 'simbolo_inicial_pila' debe pertenecer a 'alfabeto_pila'."
            )
        if not isinstance(spec["transiciones_pda"], list):
            raise SpecValidationError("PDA: 'transiciones_pda' debe ser una lista.")

    elif model_type == "petri":
        required = ["lugares", "transiciones", "arcos"]
        _check_keys(spec, required, "Red de Petri")
        place_ids = {p["id"] for p in spec["lugares"] if "id" in p}
        trans_ids = {t["id"] for t in spec["transiciones"] if "id" in t}

        if len(place_ids) != len(spec["lugares"]):
            raise SpecValidationError("Red de Petri: hay lugares sin 'id' o con 'id' duplicado.")
        if len(trans_ids) != len(spec["transiciones"]):
            raise SpecValidationError("Red de Petri: hay transiciones sin 'id' o con 'id' duplicado.")

        all_nodes = place_ids | trans_ids
        for arco in spec["arcos"]:
            orig = arco.get("de")
            dest = arco.get("a")
            if orig not in all_nodes or dest not in all_nodes:
                raise SpecValidationError(
                    f"Red de Petri: arco inválido ({orig} -> {dest}); origen o destino inexistente."
                )
            if (orig in place_ids and dest in place_ids) or (
                orig in trans_ids and dest in trans_ids
            ):
                raise SpecValidationError(
                    f"Red de Petri: arco no bipartito ({orig} -> {dest}); debe ir de lugar a transición o viceversa."
                )

    return spec


def _check_keys(spec: dict, required_keys: list[str], label: str) -> None:
    missing = [k for k in required_keys if k not in spec]
    if missing:
        raise SpecValidationError(f"{label}: faltan campos obligatorios: {', '.join(missing)}")


def inspect_and_validate(filepath: str | Path) -> tuple[str, dict]:
    spec = load_yaml_spec(filepath)
    model_type = detect_model_type(spec)
    validate_spec(spec, model_type)
    return model_type, spec


def load_model(filepath: str | Path) -> BaseModel:
    """Carga, valida y devuelve la instancia correspondiente de BaseModel."""
    model_type, spec = inspect_and_validate(filepath)
    if model_type == "dfa":
        return DFAModel(spec)
    elif model_type == "pda":
        return PDAModel(spec)
    elif model_type == "petri":
        return PetriNetModel(spec)
    else:
        raise SpecValidationError(f"Modelo no soportado para instanciación: {model_type}")
