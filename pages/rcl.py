import streamlit as st
import plotly.express as px
import pandas as pd
import numpy as np
from data.rcl.data import load_data_rcl
from data.data_modification import modification_date
from data.ipca.data import carregar_ipca


# Dicionário de meses
MESES = {
    1: "Janeiro", 2: "Fevereiro", 3: "Março", 4: "Abril",
    5: "Maio", 6: "Junho", 7: "Julho", 8: "Agosto",
    9: "Setembro", 10: "Outubro", 11: "Novembro", 12: "Dezembro",
}


# Dicionário de cores
COR_RECEITA = {
    "RECEITA CORRENTE LÍQUIDA (III) = (I - II)": "#29b09d",
    "RECEITAS CORRENTES (I)": "#0068c9",
    "DEDUÇÕES (II)": "#ff2b2b",
}



# -------------------------------------------------
# Caculos ipca
# -------------------------------------------------
def calcular_fator_correcao_ipca(df_ipca) -> dict[int, float]:
    df = df_ipca[["Ano", "Valor"]].copy().sort_values("Ano")

    df["FATOR"] = 1 + df["Valor"] / 100
    df["INDICE"] = df["FATOR"].cumprod()

    # Índice "hoje" = após aplicar a inflação do último ano
    indice_hoje = df["INDICE"].iloc[-1]

    # Fator de cada ano: quanto falta acumular *a partir* daquele ano até hoje
    # Usa o índice do ano anterior (shift), pois o valor do ano X ainda não sofreu a inflação de X
    df["INDICE_ANTERIOR"] = df["INDICE"].shift(1, fill_value=1.0)
    df["FATOR_CORRECAO"] = indice_hoje / df["INDICE_ANTERIOR"]

    return dict(zip(df["Ano"], df["FATOR_CORRECAO"]))


# -------------------------------------------------
# Configuração da página
# -------------------------------------------------
st.set_page_config(
    page_title="Receita Corrente Geral",
    page_icon="💰",
    layout="wide"
)

st.title("💰 Receita Corrente Geral")


# ==================================================
# Carregamento de Dados
# ==================================================
with st.spinner("Carregando dados..."):
    df = load_data_rcl()
    df_ipca = carregar_ipca()


# ==================================================
# Ultima Atualização
# ==================================================
try:
    resultado = modification_date(r'data/rcl/rcl-data')
    
    if resultado:
        nome, data = resultado
        
        with st.expander("📅 Ultima Atualização"):
            st.write(f"**Arquivo Recente:** {nome}")
            st.write(f"**Última Modificação:** {data.strftime('%d/%m/%Y %H:%M:%S')}")
    else:
        st.warning("Nenhum arquivo encontrado na pasta.")

except Exception as e:
    st.error(f"Erro: {e}")


# -------------------------------------------------
# Filtrar período
# -------------------------------------------------
st.sidebar.subheader("🎯 Filtros", divider=True)

ano_min = int(df["ANO"].min())
ano_max = int(df["ANO"].max())

ano_inicio, ano_fim = st.sidebar.slider(
    "Selecione o intervalo de anos",
    min_value=ano_min,
    max_value=ano_max,
    value=(ano_min, ano_max),
    step=1,
)

df = df.loc[
    (df["ANO"] >= ano_inicio) & (df["ANO"] <= ano_fim)
].copy()


# -------------------------------------------------
# Descritivas de receitas e despesas
# -------------------------------------------------
# st.subheader("📃 Descritivas de Receitas")
valores_validos = df[df["VALOR"] != 0]["VALOR"]
df_negativo = df[df["VALOR"] < 0]

df_min = valores_validos.min()
df_max = valores_validos.max()
df_mean = valores_validos.mean()
df_median = valores_validos.median()

col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    st.metric(
        label="Receita Negativa",
        value=len(df_negativo),
        help=f"Quantidade de entradas com valor negativo: {ano_inicio} a {ano_fim}"
    )
with col2:
    st.metric(
        label="Menor Entrada",
        value=f"R$ {df_min:,.2f}",
        help=f"Menor valor registrado, desconsiderando zeros: {ano_inicio} a {ano_fim}"
    )
with col3:
    st.metric(
        label="Maior Entrada",
        value=f"R$ {df_max:,.2f}",
        help=f"Maior valor registrado, desconsiderando zeros: {ano_inicio} a {ano_fim}"
    )
with col4:
    st.metric(
        label="Média",
        value=f"R$ {df_mean:,.2f}",
        help=f"Média dos valores, desconsiderando zeros: {ano_inicio} a {ano_fim}"
    )
with col5:
    st.metric(
        label="Mediana",
        value=f"R$ {df_median:,.2f}",
        help=f"Mediana dos valores, desconsiderando zeros: {ano_inicio} a {ano_fim}"
    )


if len(df_negativo) > 0:
    with st.expander("📉 Valores de entrada negativos"):
        df_neg = df[df["VALOR"] < 0].copy()
        df_neg = df_neg[["ANO", "MES_ANO", "ESPECIFICACAO", "VALOR"]]

        df_neg_total = df_neg["VALOR"].sum() * -1
        df_neg_min = df_neg["VALOR"].min() * -1
        df_neg_max = df_neg["VALOR"].max() * -1

        # Formata VALOR em reais (somente para exibição)
        df_neg["VALOR"] = df_neg["VALOR"].apply(lambda x: f"R$ {x:,.2f}")

        cola, colb, colc = st.columns(3)

        with cola:
            st.metric(label="Total de Valores Negativos", value=f"R$ {df_neg_total:,.2f}")
        with colb:
            st.metric(label="Maior Negativo", value=f"R$ {df_neg_min:,.2f}")
        with colc:
            st.metric(label="Menor Negativo", value=f"R$ {df_neg_max:,.2f}")

        st.dataframe(
            df_neg.sort_values(by="MES_ANO", ascending=False),
            hide_index=True
        )


# -------------------------------------------------
# Anexo da LRF receita corrente líquida
# -------------------------------------------------
st.subheader("📊 Receita Corrente Geral")

anexo_rcl = st.pills(
    "Tipo de Receita (Anexo LRF)",
    options=[
        "RECEITA CORRENTE LÍQUIDA (III) = (I - II)",
        "RECEITAS CORRENTES (I)",
        "DEDUÇÕES (II)",
    ],
    default="RECEITA CORRENTE LÍQUIDA (III) = (I - II)",
)

if anexo_rcl is None:
    st.warning("Selecione um tipo de receita válido.")
    st.stop()

cor = COR_RECEITA.get(anexo_rcl, "#888888")

anexo_rcl_tipo = st.segmented_control(
    "Tipo de Visualização",
    options=[
        "Gráfico Mensal",
        "Gráfico Anual",
        "Tabela de Dados",
    ],
    default="Gráfico Mensal",
)

rcl_geral = df[df['ESPECIFICACAO'] == anexo_rcl].copy()


if anexo_rcl_tipo == "Gráfico Mensal":
    rcl_geral = rcl_geral.sort_values(by="MES_ANO")

    fig_rcl = px.line(
        rcl_geral,
        x="MES_ANO",
        y="VALOR",
        markers=True,
        color_discrete_sequence=[cor],
        labels={"MES_ANO": "Mês/Ano", "VALOR": "Valor"}
    )
    fig_rcl.update_layout(
        title=dict(
            text=f"{anexo_rcl}<br><sup>Ano {ano_min} a {ano_max}</sup>",
        ),
        xaxis_title="Mês/Ano",
        yaxis_title="Valor (R$)",
        yaxis=dict(tickformat=",.2f", tickprefix="R$ ", separatethousands=True)
    )
    fig_rcl.update_traces(
        hovertemplate="Mês/Ano: %{x}<br>Valor: R$ %{y:,.2f}<extra></extra>"
    )
    st.plotly_chart(fig_rcl, width='stretch')  # FIX: width='stretch' não é parâmetro válido


elif anexo_rcl_tipo == "Gráfico Anual":
    rcl_geral_anual = rcl_geral.groupby("ANO", as_index=False).agg({"VALOR": "sum"})
    rcl_geral_anual = rcl_geral_anual.sort_values(by="ANO")

    corrigir_ipca = st.toggle("Corrigir IPCA", value=False)

    if corrigir_ipca:
        fatores = calcular_fator_correcao_ipca(df_ipca)
        ano_ref = int(df_ipca.sort_values("Ano")["Ano"].iloc[-1])

        rcl_geral_anual["VALOR"] = rcl_geral_anual.apply(
            lambda row: row["VALOR"] * fatores.get(int(row["ANO"]), 1.0),
            axis=1,
        )
        subtitulo = f"Valores corrigidos pelo IPCA — preços de {ano_ref}"
    else:
        subtitulo = "Valores nominais (sem correção)"

    fig_rcl = px.bar(
        rcl_geral_anual,
        x="ANO",
        y="VALOR",
        labels={"ANO": "Ano", "VALOR": "Valor"},
        color_discrete_sequence=[COR_RECEITA.get(anexo_rcl, "#29b09d")],
    )
    fig_rcl.update_layout(
        title=dict(
            text=f"{anexo_rcl}<br><sup>Ano {ano_min} a {ano_max} · {subtitulo}</sup>",
        ),
        xaxis_title="Ano",
        yaxis_title="Valor (R$)",
        yaxis=dict(tickformat=",.2f", tickprefix="R$ ", separatethousands=True)
    )
    fig_rcl.update_traces(
        hovertemplate="Ano: %{x}<br>Valor: R$ %{y:,.2f}<extra></extra>"
    )
    st.plotly_chart(fig_rcl, use_container_width=True)


elif anexo_rcl_tipo == "Tabela de Dados":
    st.dataframe(
        rcl_geral[['ESPECIFICACAO', "ANO", "MES_ANO", "VALOR"]].sort_values(by="MES_ANO", ascending=False), 
        hide_index=True
    )

else:
    st.warning("Selecione um tipo de visualização válido.")


# -------------------------------------------------
# ACUMULADO
# -------------------------------------------------
rcl_acumulado = df.loc[df['ESPECIFICACAO'] == anexo_rcl, 'VALOR'].sum()

st.metric(
    label=f"Acumulado de {ano_inicio} a {ano_fim}",
    value=f"R$ {rcl_acumulado:,.2f}",
    help=f"{anexo_rcl}"
)


# -------------------------------------------------
# INFORMAÇÃO
# -------------------------------------------------
if anexo_rcl == "RECEITA CORRENTE LÍQUIDA (III) = (I - II)":
    st.markdown(
        "A **Receita Corrente Líquida (RCL)** é um indicador fundamental para a gestão financeira dos municípios, pois representa a receita disponível após as deduções legais. Ela é calculada subtraindo as deduções (II) das receitas correntes (I). A RCL é utilizada para determinar os limites de gastos públicos, como o percentual destinado à educação e saúde, e para avaliar a capacidade financeira do município. Manter uma RCL saudável é crucial para garantir a sustentabilidade fiscal e a capacidade de investimento em serviços públicos essenciais."
    )
elif anexo_rcl == "RECEITAS CORRENTES (I)":
    st.markdown(
        "As **Receitas Correntes (I)** englobam todas as receitas que o município arrecada regularmente, como impostos, taxas, contribuições e transferências correntes. Essas receitas são essenciais para financiar as despesas públicas e manter os serviços oferecidos à população. As receitas correntes são a base para o cálculo da Receita Corrente Líquida (RCL) e são um indicador importante da capacidade de arrecadação do município."
    )
elif anexo_rcl == "DEDUÇÕES (II)":
    st.markdown(
        "As **Deduções (II)** referem-se às despesas obrigatórias que devem ser subtraídas das receitas correntes para calcular a Receita Corrente Líquida (RCL). Essas deduções incluem transferências constitucionais, como o Fundo de Participação dos Municípios (FPM), e outras despesas legais que reduzem a receita disponível para o município. As deduções são um componente crucial para entender a real capacidade financeira do município e para garantir que os limites de gastos públicos sejam respeitados."
    )


# -------------------------------------------------
# COMPARATIVO MENSAL
# -------------------------------------------------
st.title("📅 Comparativo Mensal")

rcl_geral["MES"] = rcl_geral["MES_ANO"].dt.month

# Seleção de múltiplos meses
meses_selecionados = st.multiselect(
    "Selecione o(s) mês(es):",
    placeholder="Selecione um ou mais meses...",
    options=list(MESES.keys()),
    default=[1],
    format_func=lambda x: MESES[x]
)

if not meses_selecionados:
    st.warning("Selecione pelo menos um mês.")
    st.stop()

nomes_meses = [MESES[m] for m in sorted(meses_selecionados)]
label_meses = " + ".join(nomes_meses)

# Filtra os meses selecionados e agrupa por ano (soma)
df_mes = (
    rcl_geral[rcl_geral["MES"].isin(meses_selecionados)]
    .groupby("ANO", as_index=False)["VALOR"]
    .sum()
    .sort_values("ANO")
)

mes_min = df_mes["ANO"].min()
mes_max = df_mes["ANO"].max()

fig_mes = px.bar(
    df_mes,
    x="ANO",
    y="VALOR",
    color_discrete_sequence=[cor],
    labels={"ANO": f"{label_meses} ao longo dos anos", "VALOR": "Valor"}
)

fig_mes.update_layout(
    title=dict(
        text=f"{anexo_rcl} | {mes_min}-{mes_max}<br><sup>{label_meses.upper()}</sup>",
    ),
    xaxis_title="Ano",
    yaxis_title="Valor (R$)",
    yaxis=dict(tickformat=",.2f", tickprefix="R$ ", separatethousands=True)
)
fig_mes.update_traces(
    hovertemplate="Ano: %{x}<br>Valor: R$ %{y:,.2f}<extra></extra>"
)

st.plotly_chart(fig_mes, width='stretch')


# -------------------------------------------------
# VARIAÇÃO % ANUAL — mesmo filtro de meses
# -------------------------------------------------
df_variacao = df_mes.copy()

df_variacao["VARIACAO"] = (
    df_variacao["VALOR"]
    .pct_change()
    .mul(100)
    .round(3)
)

df_variacao = df_variacao.dropna(subset=["VARIACAO"])

if not df_variacao.empty:
    df_variacao["COR"] = df_variacao["VARIACAO"].apply(
        lambda x: "Crescimento" if x >= 0 else "Queda"
    )

    fig_variacao = px.bar(
        df_variacao,
        x="ANO",
        y="VARIACAO",
        color="COR",
        text="VARIACAO",
        color_discrete_map={"Crescimento": "#29b09d", "Queda": "#ff2b2b"},
        labels={"VARIACAO": "Variação (%)", "ANO": "Ano", "COR": ""},
    )
    fig_variacao.add_hline(y=0, line_dash="dot", line_color="gray", line_width=1)
    fig_variacao.update_layout(
        title=dict(
            text=f"Variação % Anual — {anexo_rcl}<br><sup>{label_meses.upper()}</sup>",
        ),
        xaxis_title="Ano",
        xaxis=dict(tickmode="linear", dtick=1),
        yaxis_title="Variação (%)",
        yaxis=dict(ticksuffix="%", tickformat=".3f"),
        hovermode="x unified",
    )
    fig_variacao.update_traces(
        hovertemplate="Ano: %{x}<br>Variação: %{y:+.3f}%<extra></extra>"
    )

    fig_variacao.update_traces(
        texttemplate="%{text:+.3f}%",
        textposition="outside",   # ou "auto"
        cliponaxis=False,
        hovertemplate="Ano: %{x}<br>Variação: %{y:+.3f}%<extra></extra>"
    )

    st.plotly_chart(fig_variacao, width='stretch')


# -------------------------------------------------
# RESUMO ESTATÍSTICO
# -------------------------------------------------
st.divider()
st.subheader("📋 Resumo Estatístico")

# Calcula estatísticas base
anual_res = (
    rcl_geral.groupby("ANO", as_index=False)["VALOR"]
    .sum()
    .sort_values("ANO")
)
anual_res["VARIACAO"] = anual_res["VALOR"].pct_change() * 100
anual_res["STD"] = rcl_geral.groupby("ANO")["VALOR"].std().values

rcl_geral_res = rcl_geral.copy()
rcl_geral_res["MES"] = rcl_geral_res["MES_ANO"].dt.month
sazonal_res = (
    rcl_geral_res.groupby("MES")["VALOR"]
    .agg(["mean", "std"])
    .reset_index()
    .rename(columns={"mean": "MEDIA", "std": "STD"})
)
sazonal_res["MES_NOME"] = sazonal_res["MES"].map(MESES)

total_res    = rcl_geral["VALOR"].sum()
media_res    = rcl_geral["VALOR"].mean()
desvio_res   = rcl_geral["VALOR"].std()
cv_res       = (desvio_res / media_res * 100) if media_res != 0 else 0
mes_pico_res = rcl_geral.loc[rcl_geral["VALOR"].idxmax()]
df_pos_res   = rcl_geral[rcl_geral["VALOR"] > 0]
mes_min_res  = df_pos_res.loc[df_pos_res["VALOR"].idxmin()] if not df_pos_res.empty else None

# Métricas gerais
col_r1, col_r2, col_r3, col_r4 = st.columns(4)
with col_r1:
    st.metric("Total Acumulado", f"R$ {total_res:,.2f}")
with col_r2:
    st.metric("Média Mensal", f"R$ {media_res:,.2f}")
with col_r3:
    st.metric("Desvio Padrão Mensal", f"R$ {desvio_res:,.2f}", help=f"Coeficiente de variação: {cv_res:.1f}%")
with col_r4:
    st.metric("Mês de Pico", mes_pico_res["MES_ANO"].strftime("%m/%Y"), help=f"R$ {mes_pico_res['VALOR']:,.2f}")

# Tabela anual
st.markdown("**Totais e variações anuais**")
df_tabela_anual = anual_res[["ANO", "VALOR", "VARIACAO", "STD"]].copy()
df_tabela_anual.columns = ["Ano", "Total (R$)", "Variação (%)", "Desvio Padrão (R$)"]
df_tabela_anual["Total (R$)"]        = df_tabela_anual["Total (R$)"].apply(lambda x: f"R$ {x:,.2f}")
df_tabela_anual["Variação (%)"]      = df_tabela_anual["Variação (%)"].apply(lambda x: f"{x:+.1f}%" if pd.notna(x) else "—")
df_tabela_anual["Desvio Padrão (R$)"] = df_tabela_anual["Desvio Padrão (R$)"].apply(lambda x: f"R$ {x:,.2f}" if pd.notna(x) else "—")
st.dataframe(df_tabela_anual, hide_index=True, use_container_width=True)

# Tabela sazonal
st.markdown("**Sazonalidade — média histórica por mês**")
df_tabela_sazonal = sazonal_res[["MES_NOME", "MEDIA", "STD"]].copy()
df_tabela_sazonal.columns = ["Mês", "Média (R$)", "Desvio Padrão (R$)"]
df_tabela_sazonal["Média (R$)"]        = df_tabela_sazonal["Média (R$)"].apply(lambda x: f"R$ {x:,.2f}")
df_tabela_sazonal["Desvio Padrão (R$)"] = df_tabela_sazonal["Desvio Padrão (R$)"].apply(lambda x: f"R$ {x:,.2f}" if pd.notna(x) else "—")
st.dataframe(df_tabela_sazonal, hide_index=True, use_container_width=True)

# Expander com o texto enviado para a IA
menor_str = (
    f"{mes_min_res['MES_ANO'].strftime('%m/%Y')} (R$ {mes_min_res['VALOR']:,.2f})"
    if mes_min_res is not None else "N/A"
)

linhas_anuais_txt = []
for _, row in anual_res.iterrows():
    var = f"  →  variação: {row['VARIACAO']:+.1f}%" if pd.notna(row["VARIACAO"]) else ""
    std = f"  |  desvio padrão: R$ {row['STD']:,.2f}" if pd.notna(row["STD"]) else ""
    linhas_anuais_txt.append(f"  {int(row['ANO'])}: R$ {row['VALOR']:,.2f}{var}{std}")

linhas_sazonais_txt = []
for _, row in sazonal_res.sort_values("MES").iterrows():
    std = f"  ±  R$ {row['STD']:,.2f}" if pd.notna(row["STD"]) else ""
    linhas_sazonais_txt.append(f"  {row['MES_NOME']}: R$ {row['MEDIA']:,.2f}{std}")
