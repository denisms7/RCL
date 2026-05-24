import streamlit as st


pages = {
    "➡️ Receitas": [
        st.Page("pages/rcl.py", title="Receita Corrente Geral"),
        st.Page("pages/Transferencias.py", title="Transferências Correntes"),
        st.Page("pages/Tributario.py", title="Tributação"),
        st.Page("pages/individual.py", title="Individual"),
        st.Page("pages/Previsao_Receitas.py", title="Previsão de Receitas"),
        st.Page("pages/Analise_IA.py", title="Análise de IA"),
        st.Page("pages/Fontes_de_Dados_rcl.py", title="Fontes de Dados"),
    ],
    "➡️ Folha de Pagamento": [
        st.Page("pages/Folha.py", title="Folha de Pagamento"),
        st.Page("pages/Fontes_de_Dados_Folha.py", title="Fontes de Dados"),
    ],
}

pg = st.navigation(pages)
pg.run()
