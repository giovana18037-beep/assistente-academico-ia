"""Salva e carrega o histórico de conversa de cada aluno (um arquivo JSON por matrícula)."""

from __future__ import annotations

import json
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any

PASTA_PADRAO = Path(__file__).resolve().parent.parent / "conversas"


class ArmazenamentoConversas:
    """Guarda as conversas em conversas/<matricula>.json (pasta fora do Git)."""

    def __init__(self, pasta: Path | str | None = None) -> None:
        self.pasta = Path(pasta or os.getenv("PASTA_CONVERSAS") or PASTA_PADRAO)

    def _arquivo(self, matricula: str) -> Path:
        if not re.fullmatch(r"\w+", str(matricula)):
            raise ValueError(f"Matrícula inválida: {matricula!r}")
        return self.pasta / f"{matricula}.json"

    def carregar(self, matricula: str) -> list[dict[str, Any]]:
        """Mensagens salvas do aluno (sem a mensagem de sistema); lista vazia se não houver."""
        arquivo = self._arquivo(matricula)
        if not arquivo.exists():
            return []
        try:
            dados = json.loads(arquivo.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []  # arquivo corrompido: começa uma conversa nova
        return list(dados.get("mensagens", []))

    def salvar(self, matricula: str, historico: list[dict[str, Any]]) -> None:
        """Salva o histórico do agente, sem a mensagem de sistema (ela é recriada ao carregar)."""
        arquivo = self._arquivo(matricula)
        self.pasta.mkdir(parents=True, exist_ok=True)
        dados = {
            "matricula": str(matricula),
            "atualizado_em": datetime.now().isoformat(timespec="seconds"),
            "mensagens": [m for m in historico if m.get("role") != "system"],
        }
        temporario = arquivo.with_suffix(".tmp")
        temporario.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
        temporario.replace(arquivo)  # troca de uma vez: não deixa arquivo pela metade

    def apagar(self, matricula: str) -> None:
        self._arquivo(matricula).unlink(missing_ok=True)


def mensagens_visiveis(historico: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Só as falas do aluno e as respostas finais, sem chamadas de ferramenta."""
    return [
        {"role": m["role"], "content": m["content"]}
        for m in historico
        if m.get("role") in ("user", "assistant") and m.get("content") and not m.get("tool_calls")
    ]
