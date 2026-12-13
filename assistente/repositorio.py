"""Acesso à base de dados acadêmica simulada (arquivos JSON em data/)."""

from __future__ import annotations

import json
import math
import unicodedata
from pathlib import Path
from typing import Any

PASTA_DADOS = Path(__file__).resolve().parent.parent / "data"


class ErroConsulta(Exception):
    """Erro de consulta que pode ser mostrado ao aluno (ex.: disciplina inexistente)."""


def normalizar(texto: str) -> str:
    """Remove acentos, caixa e espaços extras para comparar nomes."""
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return " ".join(sem_acento.lower().split())


def arredondar_para_cima(valor: float) -> float:
    """Arredonda para cima com duas casas (nota necessária nunca fica abaixo do preciso)."""
    return math.ceil(round(valor * 100, 6)) / 100


def media_ponderada(notas: dict[str, float | None], pesos: dict[str, float]) -> float | None:
    """Média ponderada só das avaliações já feitas; None se nenhuma foi feita."""
    feitas = {av: nota for av, nota in notas.items() if nota is not None}
    peso_feito = sum(pesos[av] for av in feitas)
    if not peso_feito:
        return None
    return round(sum(nota * pesos[av] for av, nota in feitas.items()) / peso_feito, 2)


def nota_necessaria(
    notas: dict[str, float | None], pesos: dict[str, float], meta: float
) -> float | None:
    """Nota mínima, igual em todas as avaliações pendentes, para a média final chegar à meta."""
    pontos = sum(nota * pesos[av] for av, nota in notas.items() if nota is not None)
    peso_pendente = sum(pesos[av] for av, nota in notas.items() if nota is None)
    if not peso_pendente:
        return None
    return max(0.0, arredondar_para_cima((meta - pontos) / peso_pendente))


class RepositorioAcademico:
    """Consultas sobre alunos, notas, faltas, planos de ensino e PPC."""

    def __init__(self, pasta: Path | str = PASTA_DADOS) -> None:
        pasta = Path(pasta)
        self.alunos: list[dict[str, Any]] = self._ler(pasta / "alunos.json")
        self._notas: list[dict[str, Any]] = self._ler(pasta / "notas.json")
        self._faltas: list[dict[str, Any]] = self._ler(pasta / "faltas.json")
        self.planos: dict[str, dict[str, Any]] = self._ler(pasta / "planos_ensino.json")
        self.dados_ppc: dict[str, Any] = self._ler(pasta / "ppc.json")

    @staticmethod
    def _ler(caminho: Path) -> Any:
        with open(caminho, encoding="utf-8") as arquivo:
            return json.load(arquivo)

    @property
    def regras(self) -> dict[str, Any]:
        return self.dados_ppc["regras_aprovacao"]

    # ----- alunos e disciplinas -------------------------------------------------

    def aluno(self, matricula: str) -> dict[str, Any]:
        for aluno in self.alunos:
            if aluno["matricula"] == str(matricula):
                return aluno
        raise ErroConsulta(f"Matrícula {matricula} não encontrada.")

    def encontrar_disciplina(self, referencia: str) -> str:
        """Aceita o código ou o nome (com ou sem acento, completo ou em parte)."""
        alvo = normalizar(referencia)
        if not alvo:
            raise ErroConsulta("Informe o nome ou o código da disciplina.")
        for codigo, plano in self.planos.items():
            if alvo in (normalizar(codigo), normalizar(plano["nome"])):
                return codigo
        parecidas = [c for c, p in self.planos.items() if alvo in normalizar(p["nome"])]
        if len(parecidas) == 1:
            return parecidas[0]
        raise ErroConsulta(f"Disciplina '{referencia}' não encontrada.")

    def disciplinas_do_aluno(self, matricula: str) -> list[dict[str, Any]]:
        return [
            {
                "codigo": codigo,
                "nome": self.planos[codigo]["nome"],
                "professor": self.planos[codigo]["professor"],
                "horario": self.planos[codigo]["horario"],
            }
            for codigo in self.aluno(matricula)["disciplinas"]
        ]

    def _codigos(self, matricula: str, disciplina: str | None) -> list[str]:
        matriculadas = self.aluno(matricula)["disciplinas"]
        if not disciplina:
            return list(matriculadas)
        codigo = self.encontrar_disciplina(disciplina)
        if codigo not in matriculadas:
            nome = self.planos[codigo]["nome"]
            raise ErroConsulta(f"O aluno não está matriculado em {nome}.")
        return [codigo]

    @staticmethod
    def _registro(lista: list[dict[str, Any]], matricula: str, codigo: str) -> dict[str, Any]:
        for registro in lista:
            if registro["matricula"] == matricula and registro["disciplina"] == codigo:
                return registro
        return {}

    # ----- notas ----------------------------------------------------------------

    def notas(self, matricula: str, disciplina: str | None = None) -> list[dict[str, Any]]:
        return [self._situacao_notas(matricula, c) for c in self._codigos(matricula, disciplina)]

    def _situacao_notas(self, matricula: str, codigo: str) -> dict[str, Any]:
        pesos = self.planos[codigo]["avaliacao"]["pesos"]
        lancadas = self._registro(self._notas, matricula, codigo).get("notas", {})
        notas = {av: lancadas.get(av) for av in pesos}
        pendentes = [av for av, nota in notas.items() if nota is None]
        media = media_ponderada(notas, pesos)

        resultado: dict[str, Any] = {
            "codigo": codigo,
            "disciplina": self.planos[codigo]["nome"],
            "notas": notas,
            "pesos": pesos,
            "avaliacoes_pendentes": pendentes,
        }
        if pendentes:
            resultado["media_parcial"] = media
            resultado["situacao"] = "em andamento"
            resultado["nota_necessaria_nas_pendentes"] = nota_necessaria(
                notas, pesos, self.regras["media_aprovacao"]
            )
            return resultado

        resultado["media_final"] = media
        if media >= self.regras["media_aprovacao"]:
            resultado["situacao"] = "aprovado por nota"
        elif media >= self.regras["media_minima_exame"]:
            resultado["situacao"] = "exame de recuperação"
            resultado["nota_necessaria_no_exame"] = arredondar_para_cima(
                2 * self.regras["media_final_exame"] - media
            )
        else:
            resultado["situacao"] = "reprovado por nota"
        resultado["observacao"] = "A aprovação também depende da frequência mínima de 75%."
        return resultado

    # ----- faltas ---------------------------------------------------------------

    def faltas(self, matricula: str, disciplina: str | None = None) -> list[dict[str, Any]]:
        return [self._situacao_faltas(matricula, c) for c in self._codigos(matricula, disciplina)]

    def _situacao_faltas(self, matricula: str, codigo: str) -> dict[str, Any]:
        plano = self.planos[codigo]
        registro = self._registro(self._faltas, matricula, codigo)
        faltas = registro.get("faltas", 0)
        aulas_dadas = registro.get("aulas_dadas", 0)
        limite = math.floor(plano["aulas_total"] * (1 - self.regras["frequencia_minima"]))
        frequencia = (aulas_dadas - faltas) / aulas_dadas if aulas_dadas else 1.0

        if faltas > limite:
            situacao = "reprovado por falta"
        elif faltas == limite:
            situacao = "no limite de faltas"
        else:
            situacao = "regular"

        return {
            "codigo": codigo,
            "disciplina": plano["nome"],
            "faltas": faltas,
            "aulas_dadas": aulas_dadas,
            "aulas_total": plano["aulas_total"],
            "frequencia_atual_percentual": round(frequencia * 100, 1),
            "limite_de_faltas": limite,
            "faltas_restantes": max(0, limite - faltas),
            "situacao": situacao,
        }

    # ----- plano de ensino e PPC -----------------------------------------------

    def plano_ensino(self, disciplina: str) -> dict[str, Any]:
        codigo = self.encontrar_disciplina(disciplina)
        return {"codigo": codigo, **self.planos[codigo]}

    def ppc(self, secao: str | None = None) -> dict[str, Any]:
        if not secao:
            return self.dados_ppc
        alvo = normalizar(secao).replace(" ", "_")
        for chave, valor in self.dados_ppc.items():
            if alvo in normalizar(chave):
                return {chave: valor}
        secoes = ", ".join(self.dados_ppc)
        raise ErroConsulta(f"Seção '{secao}' não encontrada no PPC. Seções: {secoes}.")
