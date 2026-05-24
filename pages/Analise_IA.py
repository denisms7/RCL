import streamlit as st
import pandas as pd
from anthropic import Anthropic
from data.rcl.data import load_data_rcl


# ==================================================
# Configuração da página
# ==================================================
st.set_page_config(
    page_title="Análise de IA",
    page_icon="🤖",
    layout="wide",
)

st.title("🤖 Análise de IA")
st.caption("Análise gerada pelo Claude (Anthropic) com base nos dados reais de receita.")


# ==================================================
# Constantes
# ==================================================
MESES = {
    1: "Janeiro", 2: "Fevereiro", 3: "Março", 4: "Abril",
    5: "Maio", 6: "Junho", 7: "Julho", 8: "Agosto",
    9: "Setembro", 10: "Outubro", 11: "Novembro", 12: "Dezembro",
}

FOCOS = {
    "Análise Completa": (
        "Faça uma análise completa da receita. Aborde: (1) tendência geral de crescimento "
        "ou queda ao longo dos anos, com os percentuais mais relevantes; (2) padrões de "
        "sazonalidade — quais meses são historicamente mais fortes e mais fracos e por quê; "
        "(3) anos ou meses que se destacam como anomalias positivas ou negativas; "
        "(4) uma avaliação geral da saúde fiscal dessa receita; "
        "(5) recomendações práticas para o gestor municipal."
    ),
    "Tendência e Crescimento": (
        "Foque exclusivamente na tendência e no crescimento dessa receita ao longo do tempo. "
        "Analise: ritmo de crescimento médio anual, aceleração ou desaceleração recente, "
        "anos de maior e menor crescimento, e uma projeção qualitativa para os próximos anos "
        "com base no histórico observado."
    ),
    "Sazonalidade": (
        "Foque na sazonalidade dessa receita. Identifique quais meses concentram mais "
        "arrecadação, quais são os mais fracos, se há padrão recorrente entre os anos, "
        "e possíveis explicações fiscais ou econômicas para esses padrões "
        "(ex: vencimento de IPTU, ISS de serviços sazonais, etc.)."
    ),
    "Anomalias e Alertas": (
        "Foque na detecção de anomalias. Identifique anos ou meses com comportamento "
        "atípico — quedas ou saltos fora do padrão. Para cada anomalia encontrada, "
        "sugira possíveis causas (pandemia, mudança legislativa, inadimplência, etc.) "
        "e indique se o município se recuperou ou não após o evento."
    ),
}


# ==================================================
# Carregamento de Dados
# ==================================================
with st.spinner("Carregando dados..."):
    df = load_data_rcl()


# ==================================================
# Filtros
# ==================================================
col1, col2 = st.columns(2)

with col1:
    especificacao = st.selectbox(
        "Selecione a Receita",
        options=sorted(df["ESPECIFICACAO"].unique()),
    )

with col2:
    foco = st.selectbox(
        "Foco da Análise",
        options=list(FOCOS.keys()),
    )

ano_min = int(df["ANO"].min())
ano_max = int(df["ANO"].max())

ano_inicio, ano_fim = st.slider(
    "Período de análise",
    min_value=ano_min,
    max_value=ano_max,
    value=(ano_min, ano_max),
)

df_filtrado = df[
    (df["ESPECIFICACAO"] == especificacao) &
    (df["ANO"] >= ano_inicio) &
    (df["ANO"] <= ano_fim)
].copy()

if df_filtrado.empty:
    st.warning("Nenhum dado encontrado para o período selecionado.")
    st.stop()


# ==================================================
# Preparação do resumo de dados para o modelo
# ==================================================
def preparar_resumo(dataframe: pd.DataFrame, nome_receita: str) -> str:
    # Totais anuais com variação YoY
    anual = (
        dataframe.groupby("ANO")["VALOR"]
        .sum()
        .reset_index()
        .sort_values("ANO")
    )
    anual["VARIACAO"] = anual["VALOR"].pct_change() * 100

    # Média histórica por mês (sazonalidade)
    dataframe = dataframe.copy()
    dataframe["MES"] = dataframe["MES_ANO"].dt.month
    sazonal = (
        dataframe.groupby("MES")["VALOR"]
        .mean()
        .reset_index()
        .sort_values("MES")
    )
    sazonal["MES_NOME"] = sazonal["MES"].map(MESES)

    # Stats gerais
    total = dataframe["VALOR"].sum()
    media_mensal = dataframe["VALOR"].mean()
    desvio_mensal = dataframe["VALOR"].std()
    cv_mensal = (desvio_mensal / media_mensal * 100) if media_mensal != 0 else 0
    df_pos = dataframe[dataframe["VALOR"] > 0]
    mes_pico = dataframe.loc[dataframe["VALOR"].idxmax()]
    mes_menor = df_pos.loc[df_pos["VALOR"].idxmin()] if not df_pos.empty else None

    # Desvio padrão anual
    anual_std = dataframe.groupby("ANO")["VALOR"].std().reset_index()
    anual_std.columns = ["ANO", "STD"]
    anual = anual.merge(anual_std, on="ANO", how="left")

    # Desvio padrão sazonal (por mês)
    sazonal_std = dataframe.groupby("MES")["VALOR"].std().reset_index()
    sazonal_std.columns = ["MES", "STD"]
    sazonal = sazonal.merge(sazonal_std, on="MES", how="left")

    # Monta as linhas
    linhas_anuais = []
    for _, row in anual.iterrows():
        var = f"  →  variação: {row['VARIACAO']:+.1f}%" if pd.notna(row["VARIACAO"]) else ""
        std = f"  |  desvio padrão: R$ {row['STD']:,.2f}" if pd.notna(row["STD"]) else ""
        linhas_anuais.append(f"  {int(row['ANO'])}: R$ {row['VALOR']:,.2f}{var}{std}")

    linhas_sazonais = []
    for _, row in sazonal.iterrows():
        std = f"  ±  R$ {row['STD']:,.2f}" if pd.notna(row["STD"]) else ""
        linhas_sazonais.append(f"  {row['MES_NOME']}: R$ {row['VALOR']:,.2f}{std}")

    menor_str = (
        f"{mes_menor['MES_ANO'].strftime('%m/%Y')} (R$ {mes_menor['VALOR']:,.2f})"
        if mes_menor is not None else "N/A"
    )

    # Últimos 24 meses — detalhe mês a mês com variação MoM
    ultimos_24 = (
        dataframe[["MES_ANO", "VALOR"]]
        .sort_values("MES_ANO")
        .tail(24)
        .copy()
    )
    ultimos_24["VARIACAO_MOM"] = ultimos_24["VALOR"].pct_change() * 100

    linhas_24 = []
    for _, row in ultimos_24.iterrows():
        var = (
            f"  →  {row['VARIACAO_MOM']:+.1f}% vs mês anterior"
            if pd.notna(row["VARIACAO_MOM"]) else ""
        )
        linhas_24.append(
            f"  {row['MES_ANO'].strftime('%m/%Y')}: R$ {row['VALOR']:,.2f}{var}"
        )

    resumo = f"""
RECEITA ANALISADA: {nome_receita}
PERÍODO: {dataframe["ANO"].min()} a {dataframe["ANO"].max()}
TOTAL ACUMULADO NO PERÍODO: R$ {total:,.2f}
MÉDIA MENSAL: R$ {media_mensal:,.2f}
DESVIO PADRÃO MENSAL: R$ {desvio_mensal:,.2f}  (coeficiente de variação: {cv_mensal:.1f}%)
MÊS DE MAIOR ARRECADAÇÃO: {mes_pico["MES_ANO"].strftime("%m/%Y")} (R$ {mes_pico["VALOR"]:,.2f})
MÊS DE MENOR ARRECADAÇÃO (excluindo zeros): {menor_str}

TOTAIS, VARIAÇÕES E DESVIO PADRÃO ANUAIS:
{chr(10).join(linhas_anuais)}

MÉDIA E DESVIO PADRÃO POR MÊS (sazonalidade histórica):
{chr(10).join(linhas_sazonais)}

DETALHE MENSAL — ÚLTIMOS 24 MESES (com variação mês a mês):
{chr(10).join(linhas_24)}
""".strip()

    return resumo


# ==================================================
# Botão de geração
# ==================================================
st.divider()

if st.button("✨ Gerar Análise", type="primary", use_container_width=True):

    resumo = preparar_resumo(df_filtrado, especificacao)
    instrucao_foco = FOCOS[foco]

    prompt = f"""Você é um especialista em finanças públicas municipais brasileiras com profundo conhecimento da Lei de Responsabilidade Fiscal (LRF), receitas tributárias e transferências constitucionais.

Abaixo estão os dados reais de arrecadação de um município brasileiro. Com base neles, realize a análise solicitada em português, de forma clara, objetiva e útil para um gestor público.

--- DADOS ---
{resumo}
--- FIM DOS DADOS ---

INSTRUÇÃO DE FOCO:
{instrucao_foco}

Estruture sua resposta com títulos em negrito. Seja direto e use os números dos dados para embasar cada afirmação. Ao final, inclua uma seção "Pontos de Atenção" com os 2 ou 3 alertas mais importantes."""

    try:
        api_key = st.secrets.get("ANTHROPIC_API_KEY") or st.secrets.get("anthropic", {}).get("api_key")

        if not api_key:
            st.error(
                "Chave de API não encontrada. Adicione `ANTHROPIC_API_KEY` no arquivo "
                "`.streamlit/secrets.toml` do projeto."
            )
            st.code(
                '[anthropic]\nANTHROPIC_API_KEY = "sk-ant-..."',
                language="toml",
            )
            st.stop()

        client = Anthropic(api_key=api_key)

        st.subheader(f"📋 {foco} — {especificacao}")
        st.caption(f"Período: {ano_inicio} a {ano_fim}")

        with st.spinner("Claude está analisando os dados..."):
            with client.messages.stream(
                model="claude-sonnet-4-6",
                max_tokens=8096,
                messages=[{"role": "user", "content": prompt}],
            ) as stream:
                st.write_stream(stream.text_stream)

        with st.expander("🔍 Ver dados enviados para análise"):
            st.text(resumo)

    except Exception as e:
        st.error(f"Erro ao chamar a API: {e}")
