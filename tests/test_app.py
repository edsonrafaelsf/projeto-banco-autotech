import os
import tempfile
import unittest
import uuid


_test_directory = tempfile.TemporaryDirectory(prefix="rota-comum-test-")
os.environ.pop("DATABASE_URL", None)
os.environ.pop("ANTHROPIC_API_KEY", None)
os.environ["AUTOTECH_DB"] = os.path.join(_test_directory.name, "test.db")

import app as rota


class RotaComumApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rota.app.config.update(TESTING=True)
        cls.service_ids = {}
        with rota.app.app_context():
            connection = rota.db()
            for name in (
                "Apoio de leitura e matemática",
                "Plantão de inclusão digital",
            ):
                service = connection.execute(
                    "SELECT id_servico FROM servicos_acoes WHERE nome = ?", (name,)
                ).fetchone()
                cls.service_ids[name] = service["id_servico"]

    def setUp(self):
        self.client = rota.app.test_client()
        self.email = "pessoa-%s@example.org" % uuid.uuid4().hex
        self.set_capacity(self.service_ids["Apoio de leitura e matemática"], 9)
        self.set_capacity(self.service_ids["Plantão de inclusão digital"], 8)

    def register(self):
        response = self.client.post("/api/cadastro", json={
            "nome": "Pessoa de teste",
            "email": self.email,
            "senha": "senha-segura-123",
            "perfil": "Morador",
            "bairro": "Várzea",
        })
        self.assertEqual(response.status_code, 201, response.get_json())

    def set_capacity(self, service_id, capacity):
        with rota.app.app_context():
            connection = rota.db()
            connection.execute(
                "UPDATE servicos_acoes SET vagas_total = ?, vagas_disponiveis = ? WHERE id_servico = ?",
                (capacity, capacity, service_id),
            )
            connection.commit()

    def available_slots(self, service_id):
        with rota.app.app_context():
            service = rota.db().execute(
                "SELECT vagas_disponiveis FROM servicos_acoes WHERE id_servico = ?",
                (service_id,),
            ).fetchone()
            return service["vagas_disponiveis"]

    def test_recommendations_match_neighborhood_category_and_explain_reason(self):
        response = self.client.post("/api/recomendar", json={
            "texto": "Procuro reforço escolar e matemática à tarde",
            "bairro": "Várzea",
        })
        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertEqual(result["origem"], "Regras locais")
        recommendation = result["recomendacoes"][0]
        self.assertEqual(recommendation["bairro"], "Várzea")
        self.assertEqual(recommendation["categoria"], "Educação")
        self.assertIn("Várzea", recommendation["motivo"])
        self.assertGreater(recommendation["vagas_disponiveis"], 0)

    def test_rejects_empty_or_invalid_requests(self):
        empty_search = self.client.post("/api/recomendar", json={"texto": "  "})
        invalid_booking = self.client.post("/api/atendimentos", json={"id_servico": "x"})
        self.assertEqual(empty_search.status_code, 400)
        self.assertEqual(invalid_booking.status_code, 401)
        self.register()
        for invalid_id in ("x", True, 1.5):
            with self.subTest(id_servico=invalid_id):
                invalid_booking = self.client.post(
                    "/api/atendimentos", json={"id_servico": invalid_id}
                )
                self.assertEqual(invalid_booking.status_code, 400)

    def test_cannot_book_without_available_slots(self):
        service_id = self.service_ids["Plantão de inclusão digital"]
        self.set_capacity(service_id, 0)
        self.register()
        response = self.client.post("/api/atendimentos", json={"id_servico": service_id})
        self.assertEqual(response.status_code, 409)
        self.assertEqual(self.available_slots(service_id), 0)
        self.assertEqual(self.client.get("/api/atendimentos").get_json(), [])

    def test_active_duplicate_is_rejected_and_cancel_restores_slot(self):
        service_id = self.service_ids["Apoio de leitura e matemática"]
        self.set_capacity(service_id, 1)
        self.register()

        first = self.client.post("/api/atendimentos", json={"id_servico": service_id})
        duplicate = self.client.post("/api/atendimentos", json={"id_servico": service_id})
        self.assertEqual(first.status_code, 201, first.get_json())
        self.assertEqual(duplicate.status_code, 409)
        self.assertEqual(self.available_slots(service_id), 0)

        booking_id = first.get_json()["id_atendimento"]
        cancelled = self.client.post("/api/atendimentos/%d/cancelar" % booking_id, json={})
        self.assertEqual(cancelled.status_code, 200)
        self.assertEqual(cancelled.get_json()["status"], "Cancelado")
        self.assertEqual(self.available_slots(service_id), 1)

        second = self.client.post("/api/atendimentos", json={"id_servico": service_id})
        self.assertEqual(second.status_code, 201, second.get_json())
        self.assertEqual(self.available_slots(service_id), 0)

    def test_service_listing_filters_neighborhood_and_omits_full_services(self):
        service_id = self.service_ids["Apoio de leitura e matemática"]
        self.set_capacity(service_id, 0)
        response = self.client.get("/api/servicos?bairro=V%C3%A1rzea")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), [])

    def test_bootstrap_migrates_legacy_users_without_replacing_password_hash(self):
        with rota.app.app_context():
            connection = rota.db()
            connection.execute(
                """CREATE TABLE IF NOT EXISTS Usuario (
                     id_usuario INTEGER PRIMARY KEY, nome TEXT, email TEXT,
                     senha_hash TEXT, perfil TEXT, data_cadastro TEXT
                   )"""
            )
            connection.execute(
                """INSERT OR REPLACE INTO Usuario
                   (id_usuario, nome, email, senha_hash, perfil, data_cadastro)
                   VALUES (9001, 'Conta antiga', 'conta-antiga@example.org',
                           'hash-preservado', 'Profissional', '2025-01-01')"""
            )
            connection.commit()

        rota.init_database()
        with rota.app.app_context():
            migrated = rota.db().execute(
                "SELECT nome, senha_hash, perfil FROM usuarios WHERE email = ?",
                ("conta-antiga@example.org",),
            ).fetchone()
            self.assertEqual(migrated["nome"], "Conta antiga")
            self.assertEqual(migrated["senha_hash"], "hash-preservado")
            self.assertEqual(migrated["perfil"], "Agente comunitário")


if __name__ == "__main__":
    unittest.main()
