import json
from types import SimpleNamespace

from assistente.agente import AgenteAcademico


def _resposta(conteudo=None, chamadas=None):
    mensagem = SimpleNamespace(content=conteudo, tool_calls=chamadas)
    return SimpleNamespace(choices=[SimpleNamespace(message=mensagem)])


def _chamada(nome, argumentos, id_="call_1"):
    funcao = SimpleNamespace(name=nome, arguments=json.dumps(argumentos))
    return SimpleNamespace(id=id_, type="function", function=funcao)


class ClienteSimulado:
    """Imita client.chat.completions.create devolvendo respostas pré-definidas."""

    def __init__(self, respostas):
        self.respostas = list(respostas)
        self.chamadas = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.chamadas.append(kwargs)
        return self.respostas.pop(0)


def test_agente_executa_ferramenta_e_responde():
    cliente = ClienteSimulado(
        [
            _resposta(chamadas=[_chamada("consultar_notas", {"disciplina": "Processamento"})]),
            _resposta(conteudo="Você precisa tirar 6,15 na P2."),
        ]
    )
    agente = AgenteAcademico("2023001", cliente=cliente, modelo="modelo-teste")

    assert agente.perguntar("Quanto preciso na P2?") == "Você precisa tirar 6,15 na P2."
    assert len(cliente.chamadas) == 2
    assert cliente.chamadas[0]["model"] == "modelo-teste"
    resultado = json.loads(agente.historico[-2]["content"])
    assert resultado[0]["nota_necessaria_nas_pendentes"] == 6.15


def test_matricula_vem_da_sessao_e_nao_do_modelo():
    cliente = ClienteSimulado(
        [
            _resposta(chamadas=[_chamada("listar_disciplinas", {"matricula": "2023002"})]),
            _resposta(conteudo="ok"),
        ]
    )
    agente = AgenteAcademico("2023001", cliente=cliente, modelo="modelo-teste")
    agente.perguntar("Quais disciplinas o Bruno cursa?")

    resultado = json.loads(agente.historico[-2]["content"])
    codigos = [d["codigo"] for d in resultado]
    assert codigos == ["INF101", "INF103", "INF104"]  # disciplinas da Ana, não do Bruno
