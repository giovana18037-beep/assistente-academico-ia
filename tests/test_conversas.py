import pytest

from assistente.conversas import ArmazenamentoConversas, mensagens_visiveis

HISTORICO = [
    {"role": "system", "content": "instruções"},
    {"role": "user", "content": "Quanto preciso na P2?"},
    {
        "role": "assistant",
        "content": "",
        "tool_calls": [
            {
                "id": "c1",
                "type": "function",
                "function": {"name": "consultar_notas", "arguments": "{}"},
            }
        ],
    },
    {"role": "tool", "tool_call_id": "c1", "content": "[]"},
    {"role": "assistant", "content": "Você precisa de 6,15."},
]


def test_salva_carrega_e_apaga_por_aluno(tmp_path):
    armazenamento = ArmazenamentoConversas(tmp_path)
    assert armazenamento.carregar("2023001") == []

    armazenamento.salvar("2023001", HISTORICO)
    carregado = armazenamento.carregar("2023001")
    assert carregado == HISTORICO[1:]  # tudo menos a mensagem de sistema
    assert armazenamento.carregar("2023002") == []  # cada aluno tem o seu arquivo

    armazenamento.apagar("2023001")
    assert armazenamento.carregar("2023001") == []
    with pytest.raises(ValueError):
        armazenamento.carregar("../2023002")


def test_mensagens_visiveis_esconde_ferramentas():
    assert mensagens_visiveis(HISTORICO) == [
        {"role": "user", "content": "Quanto preciso na P2?"},
        {"role": "assistant", "content": "Você precisa de 6,15."},
    ]
