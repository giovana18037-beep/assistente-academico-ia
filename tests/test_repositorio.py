import pytest

from assistente.repositorio import ErroConsulta, RepositorioAcademico


@pytest.fixture
def repo():
    return RepositorioAcademico()


def test_nota_necessaria_na_p2(repo):
    (resultado,) = repo.notas("2023001", "Processamento de Imagens")
    assert resultado["situacao"] == "em andamento"
    assert resultado["avaliacoes_pendentes"] == ["P2"]
    # 0,35*5,0 + 0,30*7,0 + 0,35*P2 >= 6,0  ->  P2 >= 6,15
    assert resultado["nota_necessaria_nas_pendentes"] == 6.15


def test_reprovado_por_falta(repo):
    (resultado,) = repo.faltas("2023002", "tecnicas de construcao de programas")
    assert resultado["limite_de_faltas"] == 7
    assert resultado["faltas"] == 9
    assert resultado["situacao"] == "reprovado por falta"


def test_exame_de_recuperacao(repo):
    (resultado,) = repo.notas("2022015", "INF103")
    assert resultado["media_final"] == 4.5
    assert resultado["situacao"] == "exame de recuperação"
    assert resultado["nota_necessaria_no_exame"] == 5.5


def test_plano_de_ensino_e_ppc(repo):
    plano = repo.plano_ensino("software livre")
    assert plano["codigo"] == "INF104"
    assert "Licenças" in plano["ementa"]
    ppc = repo.ppc("atividades complementares")
    assert ppc["atividades_complementares"]["carga_horaria"] == 200


def test_disciplina_nao_matriculada(repo):
    with pytest.raises(ErroConsulta):
        repo.notas("2023002", "Otimização Combinatória")
    with pytest.raises(ErroConsulta):
        repo.aluno("0000000")
