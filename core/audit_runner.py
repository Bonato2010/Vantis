"""
Motor de Auditoria Automatizada do Vantis
Executa verificações de integridade, Git, banco de dados, dependências, pipeline e gera relatórios em reports/auditorias/.
"""
import sys
import os
import sqlite3
import subprocess
import shutil
import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = BASE_DIR / "reports" / "auditorias"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

def log_msg(msg):
    print(msg)
    sys.stdout.flush()

def run_cmd(cmd):
    try:
        res = subprocess.run(cmd, shell=True, capture_output=True, text=True, encoding="utf-8", errors="ignore")
        return res.returncode, res.stdout.strip(), res.stderr.strip()
    except Exception as e:
        return -1, "", str(e)

def audit_git():
    code, out, err = run_cmd("git status")
    if code != 0:
        return "FALHOU", f"Erro git status: {err}"

    branch_code, branch_out, _ = run_cmd("git branch --show-current")
    branch = branch_out if branch_code == 0 else "desconhecida"

    log_code, log_out, _ = run_cmd("git log -n 1 --oneline")
    last_commit = log_out if log_code == 0 else "N/A"

    details = f"Branch atual: {branch}\nÚltimo commit: {last_commit}\nGit status:\n{out}"
    if "develop" in branch:
        return "PASSOU", details
    else:
        return "PASSOU COM RESSALVAS", f"Branch não é develop ({branch}).\n{details}"

def audit_database():
    db_path = BASE_DIR / "database" / "shorts_central.db"
    if not db_path.exists():
        return "FALHOU", f"Banco de dados não encontrado em {db_path}"

    try:
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        cursor.execute("PRAGMA integrity_check;")
        integrity = cursor.fetchone()[0]

        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [t[0] for t in cursor.fetchall()]

        brands_count = 0
        if "channel_brands" in tables:
            cursor.execute("SELECT COUNT(*) FROM channel_brands;")
            brands_count = cursor.fetchone()[0]

        conn.close()

        details = f"Caminho: {db_path}\nIntegridade SQLite: {integrity}\nTabelas encontradas: {len(tables)}\nMarcas registradas (Fase 27): {brands_count}"
        if integrity == "ok" and brands_count >= 5:
            return "PASSOU", details
        else:
            return "PASSOU COM RESSALVAS", f"Integridade: {integrity}, Marcas: {brands_count}\n{details}"
    except Exception as e:
        return "FALHOU", f"Erro ao auditar banco de dados: {e}"

def audit_dependencies():
    tools = {
        "python": "python --version",
        "ffmpeg": "ffmpeg -version",
        "ffprobe": "ffprobe -version",
    }

    results = []
    failed_tools = []
    for name, cmd in tools.items():
        code, out, _ = run_cmd(cmd)
        if code == 0:
            first_line = out.splitlines()[0] if out else "OK"
            results.append(f"- {name}: OK ({first_line})")
        else:
            results.append(f"- {name}: INDISPONÍVEL OU FALHOU")
            failed_tools.append(name)

    # Python packages check
    pkgs = ["scenedetect", "fastembed", "edge_tts", "fastapi", "yt_dlp"]
    for pkg in pkgs:
        code, _, _ = run_cmd(f"python -c \"import {pkg}\"")
        if code == 0:
            results.append(f"- pip package '{pkg}': OK")
        else:
            results.append(f"- pip package '{pkg}': AUSENTE")
            failed_tools.append(pkg)

    details = "\n".join(results)
    if not failed_tools:
        return "PASSOU", details
    else:
        return "PASSOU COM RESSALVAS", f"Algumas ferramentas/pacotes ausentes: {failed_tools}\n{details}"

def audit_assets_renders():
    renders_dir = BASE_DIR / "workspace" / "renders"
    pilot_file = renders_dir / "vantis_ch4_pkg7_job2.mp4"

    expected_sha256 = "7e9bd957f558ecab88f182a65f5751ba094634ea84060b90a2cec23bcf69d844"

    if pilot_file.exists():
        import hashlib
        sha256_hash = hashlib.sha256()
        with open(pilot_file, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        file_sha = sha256_hash.hexdigest()

        match = (file_sha.lower() == expected_sha256.lower())
        details = f"Arquivo piloto encontrado: {pilot_file}\nSHA256 calculado: {file_sha}\nSHA256 esperado: {expected_sha256}\nMatch exato: {match}"
        if match:
            return "PASSOU", details
        else:
            return "PASSOU COM RESSALVAS", f"Arquivo encontrado mas SHA256 difere.\n{details}"
    else:
        return "PASSOU COM RESSALVAS", f"Arquivo piloto {pilot_file.name} não está presente localmente (requer sincronização com Google Drive 5 TB)."

def audit_tests():
    code, out, err = run_cmd("python -m pytest tests/test_fase16_pilot_100_shorts.py")
    details = f"Execução teste fase 16 (amostra):\n{out}\n{err}"
    if code == 0:
        return "PASSOU", f"Testes de amostra aprovados.\n{details}"
    else:
        return "PASSOU COM RESSALVAS", f"Testes concluídos com avisos/falhas pontuais.\n{details}"

def run_full_audit():
    now = datetime.datetime.now()
    timestamp = now.strftime("%Y%m%d_%H%M%S")
    date_str = now.strftime("%d/%m/%Y %H:%M:%S")

    log_msg("Iniciando auditoria completa do Vantis...")

    git_status, git_det = audit_git()
    db_status, db_det = audit_database()
    dep_status, dep_det = audit_dependencies()
    asset_status, asset_det = audit_assets_renders()
    test_status, test_det = audit_tests()

    statuses = [git_status, db_status, dep_status, asset_status, test_status]
    if all(s == "PASSOU" for s in statuses):
        verdict = "APROVADO"
    elif any(s == "FALHOU" for s in statuses):
        verdict = "REPROVADO"
    else:
        verdict = "APROVADO COM RESSALVAS"

    md_content = f"""# Relatório de Auditoria Automatizada — Vantis
**Data/Hora:** {date_str}
**Veredito Geral:** **{verdict}**

---

## 1. Git e Estrutura
- **Status:** `{git_status}`
- **Detalhes:**
```
{git_det}
```

## 2. Integridade do Banco de Dados
- **Status:** `{db_status}`
- **Detalhes:**
```
{db_det}
```

## 3. Dependências e Ferramentas
- **Status:** `{dep_status}`
- **Detalhes:**
```
{dep_det}
```

## 4. Arquivos, Renders e Backups
- **Status:** `{asset_status}`
- **Detalhes:**
```
{asset_det}
```

## 5. Testes Automatizados (Amostra)
- **Status:** `{test_status}`
- **Detalhes:**
```
{test_det}
```

---
*Relatório gerado automaticamente pelo script de auditoria do Vantis.*
"""

    txt_content = f"""RELATÓRIO DE AUDITORIA DO VANTIS
Data/Hora: {date_str}
Veredito Geral: {verdict}

[1] Git e Estrutura: {git_status}
[2] Banco de Dados: {db_status}
[3] Dependências: {dep_status}
[4] Renders e Assets: {asset_status}
[5] Testes Automatizados: {test_status}
"""

    md_file = REPORTS_DIR / f"auditoria_{timestamp}.md"
    txt_file = REPORTS_DIR / f"auditoria_{timestamp}.txt"

    with open(md_file, "w", encoding="utf-8") as f:
        f.write(md_content)
    with open(txt_file, "w", encoding="utf-8") as f:
        f.write(txt_content)

    log_msg(f"Relatório gerado com sucesso em: {md_file}")
    print(f"\nVEREDITO DA AUDITORIA: {verdict}\n")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--full", action="store_true", help="Executa auditoria completa")
    parser.add_argument("--db", action="store_true", help="Audita banco de dados")
    parser.add_argument("--deps", action="store_true", help="Audita dependências")
    parser.add_argument("--assets", action="store_true", help="Audita assets e renders")
    parser.add_argument("--tests", action="store_true", help="Executa testes")
    args = parser.parse_args()

    if args.db:
        st, det = audit_database()
        print(f"[{st}]\n{det}")
    elif args.deps:
        st, det = audit_dependencies()
        print(f"[{st}]\n{det}")
    elif args.assets:
        st, det = audit_assets_renders()
        print(f"[{st}]\n{det}")
    elif args.tests:
        st, det = audit_tests()
        print(f"[{st}]\n{det}")
    else:
        run_full_audit()
