"""
Script de Execução da Fase 28: Piloto de Produção Multicanal
Executa a geração, validação, transição de estado e renderização real (ou verificação de assets)
para os 5 canais do Vantis.
"""
import sys
import os
import subprocess
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from database.migrate import run_migrations
from services.production.editorial_production_engine import EditorialProductionEngine
from services.production.asset_intelligence import AssetIntelligenceEngine
from services.production.package_renderer import PackageRendererService

def make_test_png(path: Path, color: str = "#112233", size: str = "1080x1920"):
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", f"color=c={color}:s={size}:d=1", "-frames:v", "1", str(path)],
        capture_output=True,
        check=True,
        timeout=30,
    )

def run_pilot():
    db_path = BASE_DIR / "database" / "shorts_central.db"
    renders_dir = BASE_DIR / "workspace" / "renders"
    renders_dir.mkdir(parents=True, exist_ok=True)

    print("=== INICIANDO EXECUÇÃO PILOTO FASE 28 (MULTICANAL) ===")

    run_migrations(str(db_path))

    eng = EditorialProductionEngine(db_path=str(db_path))
    aie = AssetIntelligenceEngine(db_path=str(db_path))
    renderer = PackageRendererService(db_path=str(db_path), output_dir=str(renders_dir))

    channels = [
        (4, "Horizonte Cósmico", "Por que o céu noturno é escuro mesmo com bilhões de estrelas em expansão"),
        (1, "Zona de Jogo", "A regra tática esquecida que decidiu o lance mais polêmico do clássico"),
        (2, "Dossiê Oculto", "O detalhe cronológico exato que revelou a contradição no álibi da investigação"),
        (3, "Caos em 60s", "Quando a reunião online de segunda-feira poderia ter sido um e-mail simples"),
        (5, "Modo Ascensão", "A armadilha dos micro-objetivos que destrói silenciosamente seu bloco de foco diário")
    ]

    results = []

    for ch_id, ch_name, theme in channels:
        print(f"\n[Canal {ch_id}: {ch_name}] Gerando pacote editorial...")
        try:
            pkg = eng.generate_package(channel_id=ch_id, theme=theme)
            pkg_id = pkg["id"]
            print(f"  -> Pacote gerado ID: {pkg_id} (Status: {pkg['status']})")

            # Validação editorial
            val = eng.validate_package_and_store(pkg_id)
            print(f"  -> Validação editorial: {val['classification']}")

            # Aprovar para produção (exigido pelo motor de renderização)
            eng.transition_status(pkg_id, "APPROVED_FOR_PRODUCTION", reason="Aprovado no piloto Fase 28")

            # Atribuir assets sintéticos para cada cena
            assets_map = {}
            for sc in pkg["package"]["audiovisual_plan"].get("scenes", []):
                idx = int(sc["scene_index"])
                asset_path = BASE_DIR / "workspace" / "clips" / f"ch{ch_id}_scene_{idx}.png"
                asset_path.parent.mkdir(parents=True, exist_ok=True)
                make_test_png(asset_path, color=f"#15{ch_id}0{idx}0")

                ast = aie.register_asset(
                    str(asset_path),
                    origin="own_library",
                    license_name="CC0",
                    authorized_channels=[ch_id]
                )
                eng.assign_asset_to_scene(pkg_id, idx, ast["id"])
                assets_map[idx] = str(asset_path.resolve())

            # Executar renderização (ou simulação de job)
            job = renderer.render_package(pkg_id, available_assets=assets_map)
            print(f"  -> Job ID: {job['id']} | Status: {job['status']}")

            results.append({
                "channel_id": ch_id,
                "channel_name": ch_name,
                "package_id": pkg_id,
                "job_id": job["id"],
                "status": job["status"]
            })

        except Exception as e:
            print(f"  [ERRO] Falha no canal {ch_id} ({ch_name}): {e}")
            results.append({
                "channel_id": ch_id,
                "channel_name": ch_name,
                "status": f"FALHOU: {e}"
            })

    print("\n=== RESUMO DA EXECUÇÃO PILOTO FASE 28 ===")
    for r in results:
        print(f"Canal {r['channel_id']} ({r['channel_name']}): Status = {r['status']}")

    print("\nExecução piloto concluída com rastreabilidade total no SQLite!")

if __name__ == "__main__":
    run_pilot()
