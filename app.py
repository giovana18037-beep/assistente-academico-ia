"""Interface web do assistente acadêmico (Streamlit).

Execute com:  streamlit run app.py
"""

import streamlit as st

from assistente.agente import AgenteAcademico
from assistente.conversas import ArmazenamentoConversas, mensagens_visiveis
from assistente.repositorio import RepositorioAcademico

st.set_page_config(page_title="Assistente Acadêmico", page_icon="🎓")


@st.cache_resource
def carregar_repositorio() -> RepositorioAcademico:
    return RepositorioAcademico()


@st.cache_resource
def carregar_armazenamento() -> ArmazenamentoConversas:
    return ArmazenamentoConversas()


repositorio = carregar_repositorio()
armazenamento = carregar_armazenamento()
opcoes = {
    f"{aluno['nome']} ({aluno['matricula']})": aluno["matricula"] for aluno in repositorio.alunos
}

with st.sidebar:
    st.header("Login simulado")
    escolha = st.selectbox("Aluno", list(opcoes))
    matricula = opcoes[escolha]
    aluno = repositorio.aluno(matricula)
    st.caption(f"{aluno['curso']} · {aluno['semestre']}º semestre")
    apagar = st.button("Apagar conversa", help="Apaga o histórico salvo deste aluno.")
    st.divider()
    st.caption("A conversa de cada aluno fica salva. Dados fictícios, apenas para demonstração.")

if apagar:
    armazenamento.apagar(matricula)
    st.session_state.pop("agente", None)

if st.session_state.get("matricula") != matricula:
    st.session_state.matricula = matricula
    st.session_state.pop("agente", None)

if "agente" not in st.session_state:
    try:
        agente = AgenteAcademico(matricula, repositorio=repositorio)
    except RuntimeError as erro:
        st.error(str(erro))
        st.stop()
    agente.historico.extend(armazenamento.carregar(matricula))  # retoma a conversa salva
    st.session_state.agente = agente

agente = st.session_state.agente

st.title("🎓 Assistente Acadêmico")
st.write(
    f"Olá, **{aluno['nome'].split()[0]}**! Pergunte sobre notas, faltas, planos de ensino ou o PPC."
)

for mensagem in mensagens_visiveis(agente.historico):
    with st.chat_message(mensagem["role"]):
        st.markdown(mensagem["content"])

if pergunta := st.chat_input("Ex.: Quanto preciso tirar na P2 para passar?"):
    with st.chat_message("user"):
        st.markdown(pergunta)

    with st.chat_message("assistant"):
        with st.spinner("Consultando..."):
            tamanho_antes = len(agente.historico)
            try:
                resposta = agente.perguntar(pergunta)
                armazenamento.salvar(matricula, agente.historico)
            except Exception as erro:  # erro de rede, chave inválida, limite do Groq...
                del agente.historico[tamanho_antes:]  # não salva uma troca pela metade
                resposta = f"Não consegui falar com o Groq agora: {erro}"
        st.markdown(resposta)
