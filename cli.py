"""Interface de terminal do assistente acadêmico.

Execute com:  python cli.py --matricula 2023001
"""

import argparse
import sys

from assistente.agente import AgenteAcademico
from assistente.conversas import ArmazenamentoConversas, mensagens_visiveis
from assistente.repositorio import ErroConsulta, RepositorioAcademico


def main() -> int:
    parser = argparse.ArgumentParser(description="Chat do assistente acadêmico no terminal.")
    parser.add_argument(
        "--matricula", default="2023001", help="matrícula do aluno (login simulado)"
    )
    parser.add_argument("--nova", action="store_true", help="apaga a conversa salva e começa outra")
    args = parser.parse_args()

    repositorio = RepositorioAcademico()
    armazenamento = ArmazenamentoConversas()
    try:
        agente = AgenteAcademico(args.matricula, repositorio=repositorio)
    except (ErroConsulta, RuntimeError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1

    if args.nova:
        armazenamento.apagar(agente.matricula)
    agente.historico.extend(armazenamento.carregar(agente.matricula))

    print(f"Assistente Acadêmico — {agente.aluno['nome']} ({agente.matricula})")
    anteriores = mensagens_visiveis(agente.historico)
    if anteriores:
        print(f"Conversa anterior retomada ({len(anteriores)} mensagens). Últimas:")
        for mensagem in anteriores[-4:]:
            autor = "Você" if mensagem["role"] == "user" else "Assistente"
            print(f"  {autor}: {mensagem['content']}")
    print("Digite sua pergunta. Para sair, digite 'sair'.\n")

    while True:
        try:
            pergunta = input("Você: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not pergunta:
            continue
        if pergunta.lower() in {"sair", "exit", "quit"}:
            break
        tamanho_antes = len(agente.historico)
        try:
            resposta = agente.perguntar(pergunta)
            armazenamento.salvar(agente.matricula, agente.historico)
        except Exception as erro:  # erro de rede, chave inválida, limite do Groq...
            del agente.historico[tamanho_antes:]  # não salva uma troca pela metade
            resposta = f"Não consegui falar com o Groq agora: {erro}"
        print(f"\nAssistente: {resposta}\n")

    print("Até mais! Sua conversa ficou salva.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
