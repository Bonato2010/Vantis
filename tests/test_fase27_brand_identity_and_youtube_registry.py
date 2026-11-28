import shutil
import sys
import tempfile
import unittest
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from database.migrate import run_migrations
from services.production.brand_registry import BrandRegistryService
from services.production.editorial_production_engine import EditorialProductionEngine


class TestFase27BrandIdentityAndYouTubeRegistry(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = Path(tempfile.mkdtemp(prefix="vantis_f27_"))
        self.db_path = self.tmp_dir / "test_f27.db"
        run_migrations(str(self.db_path))
        self.reg = BrandRegistryService(db_path=str(self.db_path))
        self.eng = EditorialProductionEngine(db_path=str(self.db_path))

    def tearDown(self):
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_01_five_brands_seeded_with_category_separation_and_no_fake_ids(self):
        brands = self.reg.list_brands()
        self.assertEqual(len(brands), 5)
        expected = {
            1: ("Zona de Jogo", "Futebol"),
            2: ("Dossiê Oculto", "Arquivo Sombrio"),
            3: ("Caos em 60s", "Humor"),
            4: ("Horizonte Cósmico", "Ciência"),
            5: ("Modo Ascensão", "Produtividade"),
        }
        for b in brands:
            ch = b["channel_id"]
            self.assertEqual(b["brand_name"], expected[ch][0])
            self.assertEqual(b["editorial_category"], expected[ch][1])
            self.assertIsNone(b["youtube_channel_id"])
            self.assertIsNone(b["youtube_handle"])
            self.assertIsNone(b["youtube_url"])
            self.assertEqual(b["channel_status"], "CHANNEL_NOT_CREATED")
            self.assertEqual(b["oauth_status"], "OAUTH_DISCONNECTED")
            self.assertFalse(b["channel_exists_on_youtube"])
            self.assertEqual(b["branding_config"]["visual_approval_status"], "PENDING_HUMAN_APPROVAL")

    def test_02_historical_package_compatibility_and_brand_edit_persistence(self):
        pkg = self.eng.generate_package(channel_id=4, theme="Por que o céu noturno é escuro mesmo com bilhões de estrelas")
        self.assertEqual(pkg["niche"], "curiosidades")
        self.assertIn("Ciência", pkg["channel_name"])

        updated = self.reg.update_brand_identity(
            4,
            brand_name="Horizonte Cósmico Brasil",
            branding_config={"typography": "Space Grotesk Bold"},
        )
        self.assertEqual(updated["brand_name"], "Horizonte Cósmico Brasil")
        self.assertEqual(updated["editorial_category"], "Ciência")
        self.assertEqual(updated["branding_config"]["typography"], "Space Grotesk Bold")
        reloaded = self.reg.get_brand(4)
        self.assertEqual(reloaded["brand_name"], "Horizonte Cósmico Brasil")

    def test_03_validates_real_youtube_ids_and_rejects_fictitious_data(self):
        # Rejeita ID fictício / inválido
        for bad_id in ("UC_FAKE_123", "test_channel_id", "12345"):
            with self.assertRaises(ValueError):
                self.reg.register_youtube_channel(1, bad_id, "@zonadejogo_br", "https://www.youtube.com/@zonadejogo_br")

        # Rejeita URL inválida
        with self.assertRaises(ValueError):
            self.reg.register_youtube_channel(1, "UCxxxxxxxxxxxxxxxxxxxxxx", "@zonadejogo_br", "http://example.com/canal")

        # Aceita padrão válido sem simular OAuth ou verificação
        ok = self.reg.register_youtube_channel(
            1,
            "UCAbCdEfGhIjKlMnOpQrStUv",
            "@zonadejogo_oficial",
            "https://www.youtube.com/@zonadejogo_oficial",
        )
        self.assertEqual(ok["channel_status"], "CHANNEL_CREATED_UNVERIFIED")
        self.assertEqual(ok["oauth_status"], "OAUTH_DISCONNECTED")
        self.assertTrue(ok["channel_exists_on_youtube"])

    def test_04_oauth_never_simulated_and_blocks_unapproved_or_unverified_publish(self):
        pkg = self.eng.generate_package(channel_id=4, theme="Por que o céu noturno é escuro mesmo com bilhões de estrelas")

        # OAuth check sem token real continua OAUTH_DISCONNECTED
        oauth_res = self.reg.verify_oauth_connection(4)
        self.assertEqual(oauth_res["oauth_status"], "OAUTH_DISCONNECTED")

        # Bloqueio de publicação sem aprovação e sem canal verificado
        meta = self.reg.prepare_publish_metadata(pkg["id"])
        self.assertFalse(meta["ready_to_upload"])
        self.assertGreaterEqual(len(meta["blockers"]), 2)
        self.assertEqual(meta["brand_name"], "Horizonte Cósmico")
        self.assertEqual(meta["editorial_category"], "Ciência")

    def test_05_dashboard_api_integration(self):
        from fastapi.testclient import TestClient
        import web.app as webapp

        client = TestClient(webapp.app)
        r_list = client.get("/api/brands")
        self.assertEqual(r_list.status_code, 200)
        brands = r_list.json().get("brands", [])
        self.assertEqual(len(brands), 5)

        r_oauth = client.post("/api/brands/4/oauth-check")
        self.assertEqual(r_oauth.status_code, 200)
        self.assertEqual(r_oauth.json()["oauth_status"], "OAUTH_DISCONNECTED")

        r_reg = client.get("/api/brands/registry")
        self.assertEqual(r_reg.status_code, 200)
        self.assertEqual(len(r_reg.json()["channels"]), 5)

        r_mat = client.get("/api/brands/readiness-matrix")
        self.assertEqual(r_mat.status_code, 200)
        self.assertEqual(len(r_mat.json()["matrix"]), 5)

    def test_06_central_channel_registry_and_extensibility(self):
        registry = self.reg.get_central_channel_registry()
        self.assertEqual(len(registry), 5)
        for ch in registry:
            self.assertEqual(ch["language_code"], "pt-BR")
            self.assertTrue(ch["tts_config"]["is_active_voice"])
            self.assertTrue(ch["configuration_status"]["editorial_channel_internal"])
            self.assertTrue(ch["configuration_status"]["configured_in_vantis"])
            self.assertFalse(ch["configuration_status"]["external_youtube_channel_exists"])
            self.assertFalse(ch["configuration_status"]["oauth_account_authenticated"])
            self.assertFalse(ch["configuration_status"]["published_channel_active"])

        # Extensibilidade: registrar 6º canal sem reescrever pipeline
        new_ch = self.reg.register_editorial_channel(
            channel_id=6,
            brand_name="Pulso Tech",
            editorial_category="Tecnologia",
            audience="Entusiastas de tecnologia",
            narration_tone="Analítico e dinâmico",
            color_palette=["#090D16", "#06B6D4", "#FFFFFF"],
        )
        self.assertEqual(new_ch["brand_name"], "Pulso Tech")
        self.assertEqual(len(self.reg.get_central_channel_registry()), 6)

    def test_07_multichannel_readiness_matrix_reflects_real_state(self):
        self.eng.generate_package(channel_id=1, theme="A regra esquecida do impedimento que decidiu uma semifinal")
        matrix = self.reg.get_multichannel_readiness_matrix()
        self.assertEqual(len(matrix), 5)
        ch1 = next(m for m in matrix if m["channel_id"] == 1)
        ch3 = next(m for m in matrix if m["channel_id"] == 3)
        self.assertEqual(ch1["packages_count"], 1)
        self.assertEqual(ch1["scripts_available"], 1)
        self.assertGreater(ch1["assets_missing"], 0)
        self.assertIn("OAuth do YouTube desconectado (OAUTH_DISCONNECTED).", ch1["blockers"])
        self.assertEqual(ch3["packages_count"], 0)
        self.assertIn("Nenhum pacote editorial criado para este canal.", ch3["blockers"])

    def test_08_channel_specific_editorial_rules_and_cross_channel_repetition(self):
        from services.production.script_quality_engine import EditorialValidator

        pkg5 = self.eng.generate_package(channel_id=5, theme="Como organizar sua rotina matinal com foco")
        # Violação de regra específica do Canal 5 (promessa irreal)
        self.eng.update_package_manual(
            pkg5["id"],
            {"script": {"hook": "Descubra como fique rico rápido com essa fórmula mágica garantida!"}}
        )
        rep5 = self.eng.validate_package_and_store(pkg5["id"])
        self.assertFalse(rep5["checks"]["channel_specific_rules"])
        self.assertEqual(rep5["classification"], "BLOCKED")

        # Repetição entre canais distintos deve ser detectada
        pkg1 = self.eng.generate_package(channel_id=1, theme="Por que goleiros mudaram o posicionamento nos pênaltis modernos")
        pkg2 = self.eng.generate_package(channel_id=2, theme="O detalhe cronológico que revelou a contradição de um álibi real")
        same_text = pkg1["package"]["script"]["full_narration"]
        self.eng.update_package_manual(pkg2["id"], {"script": {"full_narration": same_text}, "audio_plan": {"narration_text": same_text}})
        pkg2_reloaded = self.eng.get_package(pkg2["id"])
        rep_cross = EditorialValidator().validate_package(pkg2_reloaded, peer_packages=[pkg1])
        self.assertFalse(rep_cross["checks"]["no_cross_channel_repetition"])

    def test_09_approval_linked_to_script_version_and_invalidation_on_edit(self):
        pkg = self.eng.generate_package(channel_id=4, theme="Por que o céu noturno é escuro mesmo com bilhões de estrelas")
        approved = self.eng.transition_status(pkg["id"], "APPROVED_FOR_PRODUCTION", reason="Aprovado v1")
        self.assertEqual(approved["status"], "APPROVED_FOR_PRODUCTION")
        self.assertIsNotNone(approved["package"]["production_checklist"].get("approved_script_hash"))

        # Alteração no roteiro deve invalidar a aprovação antiga automaticamente
        edited = self.eng.update_package_manual(
            pkg["id"],
            {"script": {"hook": "Novo gancho editado manualmente após revisão para testar invalidação."}},
            note="Ajuste de gancho",
        )
        self.assertEqual(edited["status"], "READY_FOR_REVIEW")
        self.assertIsNone(edited["package"]["production_checklist"].get("approved_script_hash"))
        self.assertTrue(edited["package"]["production_checklist"].get("previous_approval_invalidated"))

        # Não pode transitar para READY_TO_PUBLISH sem aprovação atual e render aprovado
        with self.assertRaises(ValueError):
            self.eng.transition_status(pkg["id"], "READY_TO_PUBLISH")


if __name__ == "__main__":
    unittest.main()
