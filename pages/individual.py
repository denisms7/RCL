import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import numpy as np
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

if not pd.api.types.is_datetime64_any_dtype(df["MES_ANO"]):
    df["MES_ANO"] = pd.to_datetime(df["MES_ANO"], format="%m/%Y")

df["ANO"] = df["MES_ANO"].dt.year.astype(int)


# ==================================================
# Filtros
# ==================================================
especificacao_id = st.selectbox(
    "Selecione a receita",
    options=sorted(df["ESPECIFICACAO"].unique())
)

df_filtrado = df[df["ESPECIFICACAO"] == especificacao_id].copy()

if df_filtrado.empty:
    st.warning("Nenhum dado encontrado para a especificação selecionada.")
    st.stop()

ano_min = int(df_filtrado["ANO"].min())
ano_max = int(df_filtrado["ANO"].max())

ano_inicio, ano_fim = st.slider(
    "Selecione o intervalo de anos",
    min_value=ano_min,
    max_value=ano_max,
    value=(ano_min, ano_max),
    step=1,
)

df_filtrado = df_filtrado[
    (df_filtrado["ANO"] >= ano_inicio) & (df_filtrado["ANO"] <= ano_fim)
].copy()

if df_filtrado.empty:
    st.warning("Nenhum dado encontrado para o período selecionado.")
    st.stop()


# ==================================================
# Métricas resumo
# ==================================================
df_anual_resumo = df_filtrado.groupby("ANO", as_index=False)["VALOR"].sum().sort_values("ANO")

total_acumulado = df_filtrado["VALOR"].sum()
media_mensal = df_filtrado["VALOR"].mean()

mes_pico = df_filtrado.loc[df_filtrado["VALOR"].idxmax()]

if len(df_anual_resumo) >= 2:
    ultimo_ano = df_anual_resumo.iloc[-1]["VALOR"]
    penultimo_ano = df_anual_resumo.iloc[-2]["VALOR"]
    variacao_yoy = ((ultimo_ano - penultimo_ano) / penultimo_ano * 100) if penultimo_ano != 0 else None
else:
    variacao_yoy = None

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        label="Total Acumulado",
        value=f"R$ {total_acumulado:,.2f}",
        help=f"Soma de todos os valores no período {ano_inicio}–{ano_fim}"
    )
with col2:
    st.metric(
        label="Média Mensal",
        value=f"R$ {media_mensal:,.2f}",
        help="Média dos valores mensais no período"
    )
with col3:
    st.metric(
        label="Mês de Pico",
        value=mes_pico["MES_ANO"].strftime("%m/%Y"),
        help=f"Mês com maior valor: R$ {mes_pico['VALOR']:,.2f}"
    )
with col4:
    if variacao_yoy is not None:
        ano_ref = int(df_anual_resumo.iloc[-1]["ANO"])
        st.metric(
            label=f"Variação {ano_ref - 1}→{ano_ref}",
            value=f"{variacao_yoy:+.1f}%",
            delta=f"{variacao_yoy:.1f}%",
            delta_color="normal",
            help="Crescimento do último ano em relação ao anterior"
        )
    else:
        st.metric(label="Variação Anual", value="—", help="Selecione ao menos 2 anos")


# ==================================================
# Controle de visualização
# ==================================================
tipo_visualizacao = st.segmented_control(
    "Tipo de Visualização",
    options=[
        "Gráfico Mensal",
        "Gráfico Anual",
        "Comparativo por Ano",
        "Variação % Anual",
        "Tabela de Dados",
    ],
    default="Gráfico Mensal",
)

if tipo_visualizacao is None:
    st.warning("Selecione um tipo de visualização.")
    st.stop()


# ==================================================
# GRÁFICO MENSAL — linha temporal completa
# ==================================================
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
        yaxis=dict(tickformat=",.2f", tickprefix="R$ "),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        hovermode="x unified",
    )
    fig.update_traces(
        mode="lines+markers",
        hovertemplate="R$ %{y:,.2f}<extra></extra>",
    )
    st.plotly_chart(fig, use_container_width=True)


# ==================================================
# GRÁFICO ANUAL — barras por ano
# ==================================================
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
        yaxis=dict(tickformat=",.2f", tickprefix="R$ "),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        hovermode="x unified",
    )
    fig.update_traces(
        hovertemplate="R$ %{y:,.2f}<extra></extra>",
    )
    st.plotly_chart(fig, use_container_width=True)


# ==================================================
# COMPARATIVO POR ANO — uma linha por ano (eixo X = mês)
# ==================================================
elif tipo_visualizacao == "Comparativo por Ano":
    MESES_LABEL = {
        1: "Jan", 2: "Fev", 3: "Mar", 4: "Abr",
        5: "Mai", 6: "Jun", 7: "Jul", 8: "Ago",
        9: "Set", 10: "Out", 11: "Nov", 12: "Dez",
    }

    df_comp = df_filtrado.copy()
    df_comp["MES"] = df_comp["MES_ANO"].dt.month
    df_comp["MES_LABEL"] = df_comp["MES"].map(MESES_LABEL)
    df_comp["ANO"] = df_comp["ANO"].astype(str)

    fig = px.line(
        df_comp.sort_values(["ANO", "MES"]),
        x="MES",
        y="VALOR",
        color="ANO",
        markers=True,
        title=f"Comparativo por Ano — {especificacao_id}",
        labels={"VALOR": "R$", "MES": "Mês", "ANO": "Ano"},
    )
    fig.update_layout(
        xaxis=dict(
            tickmode="array",
            tickvals=list(MESES_LABEL.keys()),
            ticktext=list(MESES_LABEL.values()),
        ),
        yaxis=dict(tickformat=",.2f", tickprefix="R$ "),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        hovermode="x unified",
        legend_title="Ano",
    )
    fig.update_traces(
        hovertemplate="%{fullData.name}: R$ %{y:,.2f}<extra></extra>",
    )
    st.plotly_chart(fig, use_container_width=True)

    st.caption(
        "Cada linha representa um ano. Use este gráfico para identificar "
        "padrões sazonais (meses historicamente mais fortes ou mais fracos)."
    )


# ==================================================
# VARIAÇÃO % ANUAL — crescimento YoY
# ==================================================
elif tipo_visualizacao == "Variação % Anual":
    df_yoy = (
        df_filtrado
        .groupby("ANO", as_index=False)["VALOR"]
        .sum()
        .sort_values("ANO")
    )

    df_yoy["VARIACAO"] = df_yoy["VALOR"].pct_change() * 100
    df_yoy = df_yoy.dropna(subset=["VARIACAO"])

    if df_yoy.empty:
        st.warning("São necessários ao menos 2 anos para calcular variação.")
    else:
        df_yoy["COR"] = df_yoy["VARIACAO"].apply(lambda x: "Crescimento" if x >= 0 else "Queda")

        fig = px.bar(
            df_yoy,
            x="ANO",
            y="VARIACAO",
            color="COR",
            color_discrete_map={"Crescimento": "#29b09d", "Queda": "#ff2b2b"},
            title=f"Variação % Anual (YoY) — {especificacao_id}",
            labels={"VARIACAO": "Variação (%)", "ANO": "Ano", "COR": ""},
        )
        fig.add_hline(y=0, line_dash="dot", line_color="gray", line_width=1)
        fig.update_layout(
            xaxis=dict(tickmode="linear", dtick=1),
            yaxis=dict(ticksuffix="%"),
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
            hovermode="x unified",
            showlegend=True,
        )
        fig.update_traces(
            hovertemplate="Variação: %{y:+.1f}%<extra></extra>",
        )
        st.plotly_chart(fig, use_container_width=True)

        # Tabela auxiliar
        df_yoy_tabela = df_yoy[["ANO", "VALOR", "VARIACAO"]].copy()
        df_yoy_tabela.columns = ["Ano", "Total (R$)", "Variação (%)"]
        df_yoy_tabela["Total (R$)"] = df_yoy_tabela["Total (R$)"].apply(lambda x: f"R$ {x:,.2f}")
        df_yoy_tabela["Variação (%)"] = df_yoy_tabela["Variação (%)"].apply(lambda x: f"{x:+.1f}%")
        st.dataframe(df_yoy_tabela, hide_index=True, use_container_width=True)


# ==================================================
# TABELA DE DADOS
# ==================================================
elif tipo_visualizacao == "Tabela de Dados":
    df_tabela = df_filtrado[["ANO", "MES_ANO", "ESPECIFICACAO", "VALOR"]].sort_values(
        ["ANO", "MES_ANO"]
    ).reset_index(drop=True)

    st.dataframe(df_tabela, hide_index=True, use_container_width=True)

    csv = df_tabela.to_csv(sep=";", index=False, decimal=",", encoding="utf-8-sig")
    st.download_button(
        label="📥 Baixar dados em CSV",
        data=csv,
        file_name=f"dados_{especificacao_id.replace(' ', '_')}.csv",
        mime="text/csv",
    )
