import unittest
from loader import load_model

class TestMotorFormale(unittest.TestCase):
    def test_dfa(self):
        model = load_model("recurso.yaml")
        self.assertEqual(model.current_state, "OCIOSO")
        model.step("cargar")
        self.assertEqual(model.current_state, "LISTO")
        model.step("iniciar")
        self.assertEqual(model.current_state, "PINTANDO")

    def test_pda(self):
        model = load_model("recurso_pda.yaml")
        self.assertEqual(model.current_state, "OCIOSO")
        model.step("cargar_material")
        self.assertEqual(model.current_state, "LISTO")

    def test_petri_properties_and_step(self):
        model = load_model("recurso_petri.yaml")
        props = model.analyze_properties()
        self.assertTrue(props["is_1_safe"])
        self.assertEqual(len(props["deadlocks"]), 0)
        
        # Test step by trigger on enabled transition
        enabled = model.get_enabled_transitions()
        self.assertIn("t_iniciar_torno", enabled)
        res = model.step("INICIAR_MECANIZADO")
        self.assertEqual(res["transition"], "t_iniciar_torno")
        self.assertTrue(model.is_accepted() is False or model.is_accepted() is True) # just checking method runs

if __name__ == "__main__":
    unittest.main()
