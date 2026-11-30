# VANTIS — Guia de Execução: Google Drive e Auditoria Geral

Este documento descreve como utilizar o script automatizado `VANTIS_GOOGLE_DRIVE_E_AUDITORIA.bat` para conectar o Google Drive (5 TB) e executar auditorias completas de integridade do projeto **Vantis** no ambiente Windows.

---

## 🚀 Como Executar

Dê dois cliques no arquivo `VANTIS_GOOGLE_DRIVE_E_AUDITORIA.bat` na raiz do projeto (ou execute via Prompt de Comando / PowerShell):

```cmd
VANTIS_GOOGLE_DRIVE_E_AUDITORIA.bat
```

---

## 📋 Menu Interativo

O menu principal oferece as seguintes opções:

1. **Conectar Google Drive (OAuth 2.0 5 TB):** Inicia o fluxo de autenticação oficial utilizando as credenciais configuradas e abre o navegador para autorização segura pelo operador.
2. **Verificar conexão com Google Drive e Cota:** Consulta o status atual da API do Google Drive e exibe o espaço disponível no Drive de 5 TB.
3. **Executar auditoria completa do VANTIS:** Realiza a varredura integral (Git, Banco de Dados SQLite, Dependências, Renders e Testes) e consolida os resultados.
4. **Executar auditoria de integridade do banco de dados:** Executa verificações `PRAGMA integrity_check` e validação das 35 tabelas e marcas editoriais da Fase 27.
5. **Verificar dependências e ferramentas:** Confirma a presença e versão do Python, FFmpeg, FFprobe, yt-dlp, SceneDetect e pacotes pip necessários.
6. **Verificar arquivos, renders e backups:** Confere a integridade dos artefatos de saída e histórico de produção.
7. **Executar testes automatizados (pytest):** Roda a suíte completa de testes do Vantis.
8. **Gerar relatório consolidado:** Produz arquivos detalhados em Markdown (`.md`) e resumo em texto (`.txt`) salvos na pasta `reports/auditorias/`.
9. **Sair:** Encerra o gerenciador.

---

## 📂 Relatórios Gerados

Todos os relatórios de auditoria são salvos automaticamente no diretório:
`reports/auditorias/`

Cada arquivo de relatório contém:
- Status de cada componente (`PASSOU`, `PASSOU COM RESSALVAS`, `FALHOU`, `BLOQUEADO`).
- Evidências técnicas coletadas.
- Veredito consolidado (`APROVADO`, `APROVADO COM RESSALVAS`, `REPROVADO`).

---

## 🔒 Segurança e Regras Operacionais

- O script opera exclusivamente na branch `develop`.
- Nenhuma operação destrutiva (como `git reset --hard` ou exclusão de banco) é executada.
- A autenticação do Google Drive é 100% interativa e controlada pelo operador, sem exposição de credenciais ou tokens em logs.
