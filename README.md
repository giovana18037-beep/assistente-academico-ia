# Assistente Acadêmico com IA

[![Validação de formatação](https://github.com/giovana18037-beep/trabalho_SL/actions/workflows/validacao.yml/badge.svg)](https://github.com/giovana18037-beep/trabalho_SL/actions/workflows/validacao.yml)

Chat em Python em que o aluno tira dúvidas sobre **notas, faltas, planos de ensino e PPC**.
O modelo **GPT-OSS 20B** (`openai/gpt-oss-20b`), rodando no **Groq**, responde consultando uma base de dados acadêmica
fictícia em JSON, por meio de *function calling*.

Trabalho da disciplina de Software Livre.

## Funcionalidades

- Consulta das disciplinas em que o aluno está matriculado
- Notas por avaliação, média parcial e nota necessária para aprovação
- Faltas, frequência atual e quantas faltas ainda restam (mínimo de 75% de frequência)
- Plano de ensino de cada disciplina (ementa, conteúdo, avaliação e bibliografia)
- Regras do PPC: aprovação, recuperação, estágio, TCC, atividades complementares e grade
- Interface web (Streamlit) com login simulado e interface de terminal
- Conversa salva por aluno: ao voltar, o chat continua de onde parou

## Arquitetura

```
Aluno ──> app.py / cli.py ──> AgenteAcademico ──> Groq (GPT-OSS 20B)
                                    │   ▲
                       tool calls   ▼   │  resultados em JSON
                              ferramentas.py
                                    │
                           RepositorioAcademico ──> data/*.json
```

1. O aluno faz uma pergunta na interface.
2. O agente envia a pergunta ao modelo no Groq, junto com a descrição das ferramentas.
3. Quando o modelo pede uma ferramenta (por exemplo `consultar_notas`), o agente executa a
   consulta no repositório e devolve o resultado ao modelo.
4. O modelo escreve a resposta final em português.

A matrícula vem da sessão (login), nunca do modelo: o aluno só consegue ver os próprios dados.

## Estrutura

```
.
├── .github/workflows/validacao.yml   # Action de validação
├── assistente/
│   ├── repositorio.py                # leitura da base e cálculos (média, frequência)
│   ├── ferramentas.py                # funções expostas ao modelo (function calling)
│   ├── conversas.py                  # salva o histórico de cada aluno
│   └── agente.py                     # ciclo de conversa com o Groq
├── data/                             # base de dados fictícia (JSON)
├── tests/                            # testes com pytest
├── app.py                            # interface web (Streamlit)
└── cli.py                            # interface de terminal
```

## Como executar

Requisitos: Python 3.10 ou mais novo e uma chave gratuita do Groq
([console.groq.com/keys](https://console.groq.com/keys)).

```bash
git clone https://github.com/giovana18037-beep/trabalho_SL.git
cd trabalho_SL
python -m venv .venv
source .venv/bin/activate        # Windows (Git Bash): source .venv/Scripts/activate
pip install -r requirements.txt
cp .env.example .env             # depois coloque sua chave em GROQ_API_KEY
```

Interface web (abre em `http://localhost:8501`):

```bash
streamlit run app.py
```

Interface de terminal:

```bash
python cli.py --matricula 2023001
```

As conversas ficam salvas em `conversas/<matricula>.json` (pasta fora do Git). Para começar
de novo, use o botão **Apagar conversa** na web ou `python cli.py --matricula 2023001 --nova`.

Para usar outro modelo do Groq com suporte a ferramentas (por exemplo `openai/gpt-oss-120b`),
altere `GROQ_MODEL` no `.env`.

## Alunos de exemplo

| Matrícula | Aluno | Situação para testar |
| --- | --- | --- |
| 2023001 | Ana Souza | Quanto precisa tirar na P2 de Processamento de Imagens |
| 2023002 | Bruno Lima | Reprovado por falta em Técnicas de Construção de Programas |
| 2022015 | Carla Mendes | Em exame de recuperação em Otimização Combinatória |

Outras perguntas: "Quais disciplinas estou cursando?", "Qual a ementa de Software Livre?",
"Quantas horas de atividades complementares preciso?".

## Desenvolvimento

```bash
pip install -r requirements-dev.txt
ruff format --check .
ruff check .
pytest -q
```

Essas mesmas verificações, mais a validação dos arquivos JSON, rodam na GitHub Action
**Validação de formatação** em cada push e pull request para a `main`.

Os dados de `data/` são fictícios e servem apenas para demonstração.

## Licença

Distribuído sob a licença MIT. Veja [LICENSE](LICENSE).
