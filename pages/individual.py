import streamlit as st
import plotly.express as px
import pandas as pd
from data.rcl.data import load_data_rcl


# ==================================================
# Configuração da página
# ==================================================
st.set_page_config(
    page_title="Receita Individual",
    page_icon="💰",
    layout="wide"
)

st.title("Receita Individual")


# ==================================================
# Carregamento de Dados
# ==================================================
with st.spinner("Carregando dados..."):
    df = load_data_rcl()

# Garante tipos corretos nas colunas críticas
if not pd.api.types.is_datetime64_any_dtype(df["MES_ANO"]):
    df["MES_ANO"] = pd.to_datetime(df["MES_ANO"], format="%m/%Y")

df["ANO"] = df["MES_ANO"].dt.year.astype(int)


# ==================================================
# Filtros para seleção de especificação
# ==================================================
especificacao_id = st.selectbox(
    "Selecione",
    options=sorted(df["ESPECIFICACAO"].unique())
)

df_filtrado = df[df["ESPECIFICACAO"] == especificacao_id].copy()

if df_filtrado.empty:
    st.warning("Nenhum dado encontrado para a especificação selecionada.")
    st.stop()


# ==================================================
# Controle de visualização
# ==================================================
tipo_visualizacao = st.segmented_control(
    "Tipo de Visualização",
    options=[
        "Gráfico Mensal",
        "Gráfico Anual",
        "Tabela de Dados",
    ],
    default="Gráfico Mensal",
)


# ==================================================
# Renderização conforme tipo selecionado
# ==================================================

# ---------- GRÁFICO MENSAL (linha) ----------
if tipo_visualizacao == "Gráfico Mensal":
    df_mensal = df_filtrado.sort_values("MES_ANO")

    fig = px.line(
        df_mensal,
        x="MES_ANO",
        y="VALOR",
        title=f"Receita Mensal — {especificacao_id}",
        labels={"VALOR": "R$", "MES_ANO": "Mês/Ano"},
        markers=True,
    )
    fig.update_layout(
        xaxis_tickangle=-45,
        xaxis_tickformat="%m/%Y",
        yaxis_tickformat=",.2f",
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        hovermode="x unified",
    )
    fig.update_traces(
        mode="lines+markers",                        # sem texto inline
        hovertemplate="R$ %{y:,.2f}<extra></extra>", # valor apenas no hover
    )
    st.plotly_chart(fig, use_container_width=True)

# ---------- GRÁFICO ANUAL (barra) ----------
elif tipo_visualizacao == "Gráfico Anual":
    df_anual = (
        df_filtrado
        .groupby("ANO", as_index=False)["VALOR"]
        .sum()
        .sort_values("ANO")
    )

    fig = px.bar(
        df_anual,
        x="ANO",
        y="VALOR",
        title=f"Receita Anual — {especificacao_id}",
        labels={"VALOR": "R$", "ANO": "Ano"},
    )
    fig.update_layout(
        xaxis=dict(tickmode="linear", dtick=1),
        yaxis_tickformat=",.2f",
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        hovermode="x unified",
    )
    fig.update_traces(
        texttemplate=None,                           # sem texto inline nas barras
        hovertemplate="R$ %{y:,.2f}<extra></extra>", # valor apenas no hover
    )
    st.plotly_chart(fig, use_container_width=True)

# ---------- TABELA DE DADOS ----------
elif tipo_visualizacao == "Tabela de Dados":
    st.dataframe(df_filtrado, use_container_width=True)
