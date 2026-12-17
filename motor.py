import argparse
import sys
try:
    import readline
except ImportError:
    pass
from loader import load_model, SpecValidationError


def main():
    parser = argparse.ArgumentParser(
        description="Motor unificado de ejecución de modelos formales (DFA, PDA, Redes de Petri)."
    )
    parser.add_argument("yaml_file", help="Ruta al archivo YAML de especificación (busca por defecto en specs/).")
    args = parser.parse_args()

    try:
        model = load_model(args.yaml_file)
        name = model.spec.get("recurso") or model.spec.get("proceso") or model.spec.get("nombre") or "Sin_Nombre"
        model_type = type(model).__name__
        
        print("=" * 65)
        print(f"   MOTOR UNIFICADO DE MODELOS FORMALES - {model_type.upper()}")
        print("=" * 65)
        print(f"✔ Recurso / Proceso : {name}")
        print(f"✔ Tipo de Modelo    : {model_type}")
        print(f"✔ Estado Inicial    : {model.status_summary()}")
        print("-" * 65)
        print("Introduce eventos/triggers uno a uno (o escribe 'salir' para finalizar):")
        if hasattr(model, "alphabet") and model.alphabet:
            print(f"Catálogo de eventos: {', '.join(model.alphabet)}")
        elif hasattr(model, "transition_names") and model.transition_names:
            print(f"Transiciones disponibles: {', '.join(model.transition_names)}")
        
        print("\n--- Función de Transición / Reglas Definidas ---")
        if hasattr(model, "get_transition_function_description"):
            for line in model.get_transition_function_description():
                print(line)
        print("-" * 65)

        while True:
            try:
                print("\n--- Transiciones Habilitadas en el Estado Actual ---")
                if hasattr(model, "get_available_transitions"):
                    avail = model.get_available_transitions()
                    if avail:
                        for a in avail:
                            print(f"  ➜ {a}")
                    else:
                        print("  ⚠ Ninguna transición disponible (estado bloqueado o final).")
                print("-" * 65)

                prompt = f"[{model.status_summary()}] Evento/Trigger ➜ "
                user_input = input(prompt).strip()

                if not user_input:
                    continue
                if user_input.lower() == "salir":
                    break

                # Parámetros opcionales para redes de petri (espera o duración)
                waiting_time = 0.0
                if model_type == "PetriNetModel":
                    wait_str = input("  ↳ ¿Tiempo de espera previo en minutos? [0.0]: ").strip()
                    if wait_str:
                        try:
                            waiting_time = float(wait_str)
                        except ValueError:
                            waiting_time = 0.0

                result = model.step(user_input, waiting_time=waiting_time)
                print(f"✔ Transición ejecutada exitosamente: {result}")

                if model.is_accepted():
                    print("🎉 ¡Hito alcanzado! El proceso se encuentra en estado de aceptación/éxito.")

            except (ValueError, RuntimeError) as err:
                print(f"❌ {err}")
            except KeyboardInterrupt:
                print("\nSimulación interrumpida por el usuario.")
                break

        print("\n" + "=" * 65)
        print("                REPORTE DE AUDITORÍA Y TRAZABILIDAD")
        print("=" * 65)
        print(f"Estado / Marcado Final: {model.status_summary()}")
        print(f"Total de pasos ejecutados: {len(model.history)}")
        for i, h in enumerate(model.history, 1):
            print(f"  {i}. {h}")

        if hasattr(model, "diagnose_trace"):
            diag = model.diagnose_trace()
            if isinstance(diag, dict):
                print("\n--- Diagnóstico Causal ---")
                print(f"Tiempo Total: {diag.get('total_time', 0.0):.1f}m | Nominal: {diag.get('total_nominal', 0.0):.1f}m")
                for d in diag.get("diagnosticos", []):
                    print(f"  • [{d['tipo']}] en '{d['etapa']}': +{d['demora']} ({d['detalle']})")

        if model.is_accepted():
            print("\n✔ RESULTADO FINAL: Traza ACEPTADA / Proceso exitoso.")
        else:
            print("\n❌ RESULTADO FINAL: Proceso incompleto o no aceptado.")

    except (FileNotFoundError, SpecValidationError, Exception) as exc:
        print(f"❌ [ERROR] {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()
