# Motor Unificado de Modelos Formales

Motor modular en Python para cargar, validar y simular **Autómatas Finitos Deterministas (DFA)**, **Autómatas de Pila (PDA)** y **Redes de Petri (DES)** a partir de especificaciones declarativas en **YAML**.

Desarrollado como proyecto académico alineado con los formalismos de Teoría de la Computación y Sistemas de Eventos Discretos (Sesiones 11 y 12).

---

## Características Principales

- **Desacoplamiento total:** Las reglas del proceso viven en archivos YAML dentro de `specs/`; la lógica de ejecución reside en el motor.
- **Detección automática:** `loader.py` identifica si la especificación corresponde a un `DFA`, `PDA` o `Red de Petri` y valida su estructura antes de instanciar.
- **Arquitectura polimórfica:** Todos los modelos extienden de `BaseModel` (`models/base.py`) compartiendo una interfaz uniforme (`reset`, `step`, `status_summary`, `is_accepted`).
- **Álgebra de Redes de Petri:** Implementación clásica basada en la 5-tupla $PN = (P, T, F, W, M_0)$, matriz de incidencia $C = I^+ - I^-$ y ecuación de estado:
  $$M_{k+1} = M_k + C \cdot u_k$$
- **Desambiguación y diagnóstico:** Soporte para _triggers_ condicionados al marcado actual, trazabilidad completa y diagnóstico causal de demoras (fricción por recursos, calidad de insumos y variabilidad operativa).

---

## Estructura del Proyecto

```text
.
├── loader.py            # Resolución de rutas, detección, validación y fábrica de modelos
├── motor.py             # Orquestador CLI para simulación interactiva y auditoría
├── models/
│   ├── __init__.py
│   ├── base.py          # Clase abstracta BaseModel
│   ├── dfa.py           # Autómata Finito Determinista (DFAModel)
│   ├── pda.py           # Autómata de Pila (PDAModel)
│   └── petri.py         # Red de Petri con matrices y diagnóstico (PetriNetModel)
└── specs/               # Especificaciones YAML de los modelos y procesos
    ├── orden_venta_dfa.yaml
    ├── ensamble_pda.yaml
    ├── venta_almacen.yaml
    └── produccion_planta.yaml
```

---

## Requisitos e Instalación

- **Python 3.10+**
- **PyYAML**

```bash
pip install pyyaml
```

_(Opcional)_ Si deseas imprimir tablas formateadas en módulos auxiliares:

```bash
pip install tabulate
```

---

## Uso

El motor busca los archivos YAML por defecto dentro de la carpeta `specs/`, aunque también acepta rutas explícitas.

```bash
# Ejecutar un modelo de venta y despacho (Red de Petri)
python motor.py venta_almacen.yaml

# Ejecutar un modelo de producción con recursos y retrabajo (Red de Petri)
python motor.py produccion_planta.yaml

# Ejecutar un ciclo de vida de orden de venta (DFA)
python motor.py orden_venta_dfa.yaml

# Ejecutar un flujo con subprocesos anidados (PDA)
python motor.py ensamble_pda.yaml
```

También puedes pasar la ruta completa:

```bash
python motor.py specs/produccion_planta.yaml
```

Durante la simulación interactiva:

- Ingresa el nombre del **evento**, **trigger** o **ID de transición** uno a uno.
- En Redes de Petri, puedes indicar un tiempo de espera previo (en minutos) para simular contención de recursos.
- Escribe `salir` en cualquier momento para finalizar y ver el **reporte de auditoría y trazabilidad**.

---

## Formato de Especificación YAML

### 1. Red de Petri (`tipo: petri`)

Define lugares (`lugares`), transiciones (`transiciones`) y arcos bipartitos (`arcos`):

```yaml
tipo: petri
proceso: Venta_Y_Despacho_Almacen
lugares:
  - id: p_solicitud
    tokens_iniciales: 1
  - id: p_despachado
    tipo: sumidero
    tokens_iniciales: 0
transiciones:
  - id: t_despachar
    trigger: DESPACHAR
    duracion_nominal: 12
arcos:
  - de: p_solicitud
    a: t_despachar
    peso: 1
  - de: t_despachar
    a: p_despachado
    peso: 1
```

### 2. Autómata Finito Determinista (`tipo: dfa`)

Define `estado_inicial`, `estados_finales` (`exito`/`falla`), `eventos` y `transiciones`.

### 3. Autómata de Pila (`tipo: pda`)

Define `estado_inicial`, `simbolo_inicial_pila`, `alfabeto_pila`, `estados_finales`, `eventos` y `transiciones_pda` con reglas `(de, evento, tope_pila) -> (a, apilar)`.

---

## Licencia

Proyecto desarrollado con fines académicos para la cátedra de Teoría de la Computación y Lenguajes Formales.
