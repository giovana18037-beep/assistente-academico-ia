"""Ferramentas expostas ao modelo (function calling).

A matrícula nunca é um parâmetro das ferramentas: ela vem da sessão do aluno logado,
então o modelo não consegue consultar dados de outra pessoa.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from assistente.repositorio import ErroConsulta, RepositorioAcademico

_DISCIPLINA_OPCIONAL = {
    "type": "object",
    "properties": {
        "disciplina": {
            "type": "string",
            "description": (
                "Nome ou código da disciplina, por exemplo 'Processamento de Imagens'. "
                "Omita para consultar todas as disciplinas do aluno."
            ),
        }
    },
}

FERRAMENTAS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "listar_disciplinas",
            "description": "Lista as disciplinas em que o aluno está matriculado no semestre.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "consultar_notas",
            "description": (
                "Notas do aluno por avaliação, pesos, média e situação. Para avaliações "
                "pendentes, informa a nota necessária para atingir a média de aprovação; "
                "em exame, informa a nota necessária no exame."
            ),
            "parameters": _DISCIPLINA_OPCIONAL,
        },
    },
    {
        "type": "function",
        "function": {
            "name": "consultar_faltas",
            "description": (
                "Faltas do aluno, frequência atual, limite de faltas (75% de frequência "
                "mínima), faltas restantes e situação."
            ),
            "parameters": _DISCIPLINA_OPCIONAL,
        },
    },
    {
        "type": "function",
        "function": {
            "name": "consultar_plano_ensino",
            "description": (
                "Plano de ensino de uma disciplina: professor, horário, ementa, conteúdo, "
                "avaliação com pesos e bibliografia."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "disciplina": {
                        "type": "string",
                        "description": "Nome ou código da disciplina.",
                    }
                },
                "required": ["disciplina"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "consultar_ppc",
            "description": (
                "Projeto Pedagógico do Curso (PPC): regras de aprovação e recuperação, "
                "estágio, TCC, atividades complementares e grade curricular."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "secao": {
                        "type": "string",
                        "enum": [
                            "regras_aprovacao",
                            "estagio",
                            "tcc",
                            "atividades_complementares",
                            "grade_curricular",
                        ],
                        "description": "Seção do PPC. Omita para receber o PPC inteiro.",
                    }
                },
            },
        },
    },
]


def executar_ferramenta(
    repositorio: RepositorioAcademico,
    matricula: str,
    nome: str,
    argumentos: str | dict[str, Any] | None,
) -> str:
    """Executa a ferramenta pedida pelo modelo e devolve o resultado em JSON."""
    try:
        if isinstance(argumentos, str):
            argumentos = json.loads(argumentos or "{}")
        argumentos = dict(argumentos or {})
    except ValueError:
        return _json({"erro": "Argumentos inválidos (JSON malformado)."})

    # Mesmo que o modelo tente passar outra matrícula, ela é ignorada.
    argumentos.pop("matricula", None)

    funcoes: dict[str, Callable[..., Any]] = {
        "listar_disciplinas": lambda: repositorio.disciplinas_do_aluno(matricula),
        "consultar_notas": lambda disciplina=None: repositorio.notas(matricula, disciplina),
        "consultar_faltas": lambda disciplina=None: repositorio.faltas(matricula, disciplina),
        "consultar_plano_ensino": lambda disciplina: repositorio.plano_ensino(disciplina),
        "consultar_ppc": lambda secao=None: repositorio.ppc(secao),
    }
    if nome not in funcoes:
        return _json({"erro": f"Ferramenta desconhecida: {nome}."})

    try:
        return _json(funcoes[nome](**argumentos))
    except ErroConsulta as erro:
        return _json({"erro": str(erro)})
    except TypeError:
        return _json({"erro": f"Parâmetros inválidos para {nome}: {sorted(argumentos)}."})


def _json(dados: Any) -> str:
    return json.dumps(dados, ensure_ascii=False)
