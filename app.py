from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

from text_similarity import (
    append_history,
    build_history_row,
    compare_texts,
    highlight_terms_html,
    load_history,
    read_text_file,
)

BASE_DIR = Path(__file__).resolve().parent
HISTORY_CSV = BASE_DIR / "historico_comparacoes.csv"

st.set_page_config(
    page_title="Comparador de Similaridade Textual",
    page_icon="📄",
    layout="wide",
)

st.title("📄 Comparador de Similaridade Textual")
st.caption(
    "Sistema web para comparação de textos com índice de similaridade, termos em comum, trechos coincidentes e histórico em CSV."
)

with st.sidebar:
    st.header("Configurações")
    remove_stopwords = st.checkbox("Remover stopwords em português", value=False)
    show_normalized = st.checkbox("Exibir textos normalizados", value=True)
    st.markdown("---")
    st.subheader("Como testar hoje")
    st.markdown(
        "1. Cole dois textos ou envie dois arquivos .txt.\n"
        "2. Clique em **Comparar textos**.\n"
        "3. Analise os índices, os termos em comum e os trechos coincidentes.\n"
        "4. Baixe o CSV do histórico para usar no artigo."
    )

st.subheader("Entrada dos textos")
mode = st.radio(
    "Escolha a forma de entrada:",
    options=["Digitar textos", "Enviar arquivos .txt"],
    horizontal=True,
)

text1 = ""
text2 = ""
label1 = "Texto 1"
label2 = "Texto 2"

if mode == "Digitar textos":
    col1, col2 = st.columns(2)
    with col1:
        label1 = st.text_input("Título do texto 1", value="Texto 1")
        text1 = st.text_area("Conteúdo do texto 1", height=260, placeholder="Cole aqui o primeiro texto...")
    with col2:
        label2 = st.text_input("Título do texto 2", value="Texto 2")
        text2 = st.text_area("Conteúdo do texto 2", height=260, placeholder="Cole aqui o segundo texto...")
else:
    col1, col2 = st.columns(2)
    with col1:
        file1 = st.file_uploader("Arquivo .txt 1", type=["txt"], key="file1")
        if file1:
            label1 = file1.name
            text1 = read_text_file(file1)
            st.text_area("Pré-visualização do arquivo 1", value=text1, height=220, disabled=True)
    with col2:
        file2 = st.file_uploader("Arquivo .txt 2", type=["txt"], key="file2")
        if file2:
            label2 = file2.name
            text2 = read_text_file(file2)
            st.text_area("Pré-visualização do arquivo 2", value=text2, height=220, disabled=True)

compare_clicked = st.button("Comparar textos", type="primary", use_container_width=True)

if compare_clicked:
    if not text1.strip() or not text2.strip():
        st.error("Preencha os dois textos ou envie dois arquivos .txt antes de comparar.")
    else:
        result = compare_texts(text1, text2, remove_stopwords=remove_stopwords)

        row = build_history_row(label1, label2, result)
        row["data_hora"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        history_df = append_history(HISTORY_CSV, row)

        st.success("Comparação realizada com sucesso.")

        st.subheader("Resultado da comparação")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Jaccard (%)", f"{result.similarity_jaccard:.2f}")
        m2.metric("Overlap (%)", f"{result.similarity_overlap:.2f}")
        m3.metric("Sequência (%)", f"{result.similarity_sequence:.2f}")
        m4.metric("Termos em comum", len(result.common_terms))

        with st.expander("Interpretação rápida dos índices", expanded=True):
            st.markdown(
                "- **Jaccard**: mede a semelhança lexical com base nos termos únicos em comum.\n"
                "- **Overlap**: mostra quanto do menor conjunto de termos aparece no outro texto.\n"
                "- **Sequência**: compara a proximidade geral entre os textos já normalizados.\n"
                "Para o artigo, você pode usar **Jaccard** como índice principal."
            )

        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown(f"**{label1}**")
            st.write(f"Tokens: {result.token_count_text1} | Termos únicos: {result.unique_terms_text1}")
        with col_b:
            st.markdown(f"**{label2}**")
            st.write(f"Tokens: {result.token_count_text2} | Termos únicos: {result.unique_terms_text2}")

        st.subheader("Termos em comum")
        if result.common_terms:
            st.write(", ".join(result.common_terms[:200]) + (" ..." if len(result.common_terms) > 200 else ""))
        else:
            st.info("Nenhum termo em comum foi identificado com a configuração atual.")

        st.subheader("Trechos coincidentes")
        if result.common_fragments:
            for idx, fragment in enumerate(result.common_fragments, start=1):
                st.markdown(f"**Trecho {idx}:** {fragment}")
        else:
            st.info("Não foram encontrados trechos coincidentes relevantes com o tamanho mínimo configurado internamente.")

        st.subheader("Destaque visual dos termos coincidentes")
        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f"**{label1}**")
            st.markdown(highlight_terms_html(text1, result.common_terms), unsafe_allow_html=True)
        with col2:
            st.markdown(f"**{label2}**")
            st.markdown(highlight_terms_html(text2, result.common_terms), unsafe_allow_html=True)

        if show_normalized:
            st.subheader("Textos normalizados")
            n1, n2 = st.columns(2)
            with n1:
                st.text_area("Texto 1 normalizado", result.normalized_text1, height=200)
            with n2:
                st.text_area("Texto 2 normalizado", result.normalized_text2, height=200)

        st.subheader("Histórico de comparações")
        st.dataframe(history_df, use_container_width=True)
        st.download_button(
            label="Baixar histórico em CSV",
            data=history_df.to_csv(index=False).encode("utf-8-sig"),
            file_name="historico_comparacoes.csv",
            mime="text/csv",
            use_container_width=True,
        )

st.markdown("---")
st.subheader("Histórico já salvo")
history_df = load_history(HISTORY_CSV)
st.dataframe(history_df, use_container_width=True)

with st.expander("Arquitetura resumida do sistema"):
    st.markdown(
        "**Camada de apresentação:** interface web em Streamlit.\n\n"
        "**Camada de aplicação:** leitura dos textos, normalização, tokenização, cálculo das métricas e geração do destaque visual.\n\n"
        "**Camada de persistência:** arquivo CSV para histórico das comparações."
    )
