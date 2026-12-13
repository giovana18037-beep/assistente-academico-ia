"""Agente que conversa com o aluno usando um modelo no Groq com function calling."""

from __future__ import annotations

import os
from typing import Any

from assistente.ferramentas import FERRAMENTAS, executar_ferramenta
from assistente.repositorio import RepositorioAcademico

MODELO_PADRAO = "openai/gpt-oss-20b"

INSTRUCOES = """Você é o Assistente Acadêmico da universidade. Responda sempre em português,
de forma clara e curta.

Você está conversando com {nome} (matrícula {matricula}), do curso de {curso}, {semestre}º
semestre. Você só tem acesso aos dados desse aluno.

Regras:
- Use as ferramentas para buscar notas, faltas, planos de ensino e regras do PPC. Nunca
  invente notas, faltas, datas ou regras.
- Ao falar de aprovação, considere a nota e a frequência (mínimo de 75%).
- Se o aluno perguntar quanto precisa tirar, use a nota necessária informada pela ferramenta.
- Se a informação não existir na base, diga isso e sugira procurar a coordenação do curso.
- Não responda sobre outros alunos."""


def criar_cliente() -> Any:
    """Cria o cliente do Groq com a chave do arquivo .env."""
    from dotenv import load_dotenv
    from groq import Groq

    load_dotenv()
    chave = os.getenv("GROQ_API_KEY", "")
    if not chave or chave == "coloque_sua_chave_aqui":
        raise RuntimeError(
            "Defina GROQ_API_KEY no arquivo .env (copie de .env.example). "
            "Crie a chave em https://console.groq.com/keys"
        )
    return Groq(api_key=chave)


class AgenteAcademico:
    """Mantém o histórico da conversa e executa as ferramentas pedidas pelo modelo."""

    def __init__(
        self,
        matricula: str,
        cliente: Any | None = None,
        repositorio: RepositorioAcademico | None = None,
        modelo: str | None = None,
        max_rodadas: int = 5,
    ) -> None:
        self.repositorio = repositorio or RepositorioAcademico()
        self.aluno = self.repositorio.aluno(matricula)
        self.matricula = self.aluno["matricula"]
        self.cliente = cliente or criar_cliente()
        self.modelo = modelo or os.getenv("GROQ_MODEL") or MODELO_PADRAO
        self.max_rodadas = max_rodadas
        self.historico: list[dict[str, Any]] = [
            {"role": "system", "content": INSTRUCOES.format(**self.aluno)}
        ]

    def perguntar(self, mensagem: str) -> str:
        """Envia a pergunta ao modelo e devolve a resposta final em texto."""
        self.historico.append({"role": "user", "content": mensagem})

        for _ in range(self.max_rodadas):
            resposta = self.cliente.chat.completions.create(
                model=self.modelo,
                messages=self.historico,
                tools=FERRAMENTAS,
                tool_choice="auto",
                temperature=0.2,
            )
            mensagem_modelo = resposta.choices[0].message
            chamadas = mensagem_modelo.tool_calls or []

            if not chamadas:
                texto = (mensagem_modelo.content or "").strip()
                self.historico.append({"role": "assistant", "content": texto})
                return texto

            self.historico.append(
                {
                    "role": "assistant",
                    "content": mensagem_modelo.content or "",
                    "tool_calls": [
                        {
                            "id": chamada.id,
                            "type": "function",
                            "function": {
                                "name": chamada.function.name,
                                "arguments": chamada.function.arguments,
                            },
                        }
                        for chamada in chamadas
                    ],
                }
            )
            for chamada in chamadas:
                resultado = executar_ferramenta(
                    self.repositorio,
                    self.matricula,
                    chamada.function.name,
                    chamada.function.arguments,
                )
                self.historico.append(
                    {"role": "tool", "tool_call_id": chamada.id, "content": resultado}
                )

        texto = "Não consegui concluir a consulta agora. Tente reformular a pergunta."
        self.historico.append({"role": "assistant", "content": texto})
        return texto
