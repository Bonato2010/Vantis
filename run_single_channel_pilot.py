"""
Script de Execução do Piloto do Canal 4 (Horizonte Cósmico) - Fase 28
"""
import sys
import os
import subprocess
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

def run_ch4_pilot():
    db_path = BASE_DIR / "database" / "shorts_central.db"
    renders_dir = BASE_DIR / "workspace" / "renders"
    renders_dir.mkdir(parents=True, exist_ok=True)

    print("=== INICIANDO PILOTO CANAL 4 (HORIZONTE CÓSMICO) — FASE 28 ===")
    run_migrations(str(db_path))

    eng = EditorialProductionEngine(db_path=str(db_path))
    aie = AssetIntelligenceEngine(db_path=str(db_path))
    renderer = PackageRendererService(db_path=str(db_path), output_dir=str(renders_dir))

    ch_id = 4
    ch_name = "Horizonte Cósmico"
    theme = "Por que o céu noturno é escuro mesmo com bilhões de estrelas em expansão"

    pkg = eng.generate_package(channel_id=ch_id, theme=theme)
    pkg_id = pkg["id"]
    print(f"Pacote gerado ID: {pkg_id} | Status: {pkg['status']}")

    val = eng.validate_package_and_store(pkg_id)
    print(f"Validação editorial: {val['classification']}")

    eng.transition_status(pkg_id, "APPROVED_FOR_PRODUCTION", reason="Aprovado no piloto Fase 28")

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

    print("Executando renderização do pacote...")
    job = renderer.render_package(pkg_id, available_assets=assets_map)
    print(f"Job ID: {job['id']} | Status: {job['status']} | Output: {job.get('output_path')}")

if __name__ == "__main__":
    run_ch4_pilot()
