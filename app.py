"""Aplicação Streamlit do Data Pilot."""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv

from data_pilot import metrics
from data_pilot.assistant import ask_data_pilot
from data_pilot.data_pipeline import RAW_PATH, load_clean_sales

load_dotenv(Path(__file__).resolve().parent / ".env")

st.set_page_config(page_title="Data Pilot | Vendas", page_icon="📊", layout="wide")


@st.cache_data(show_spinner="Preparando os dados de vendas...")
def get_sales_data(raw_file_mtime: float):
    return load_clean_sales()


def brl(value: float) -> str:
    formatted = f"R$ {value:,.2f}"
    return formatted.replace(",", "X").replace(".", ",").replace("X", ".")


try:
    sales = get_sales_data(RAW_PATH.stat().st_mtime)
except (FileNotFoundError, ValueError, OSError) as error:
    st.error(f"Não foi possível carregar os dados: {error}")
    st.stop()

with st.sidebar:
    st.title("Data Pilot")
    st.caption("Painel de vendas com análise em linguagem natural")
    page = st.radio("Navegação", ["Painel", "Converse com os dados"], label_visibility="collapsed")
    st.divider()
    st.caption(f"Fonte atual: `{RAW_PATH.name}`")

if page == "Painel":
    st.title("Painel de vendas")
    st.write("Acompanhe os principais indicadores dos pedidos concluídos.")

    categories = sorted(sales["category"].dropna().astype(str).unique())
    selected_category = st.selectbox("Categoria", ["Todas"] + categories)
    category = None if selected_category == "Todas" else selected_category

    revenue = metrics.total_revenue(sales, category)
    orders = metrics.completed_order_count(sales, category)
    ticket = metrics.average_order_value(sales, category)
    customers = metrics.unique_customer_count(sales, category)
    per_customer = metrics.revenue_per_customer(sales, category)

    cards = st.columns(5)
    cards[0].metric("Receita total", brl(revenue))
    cards[1].metric("Pedidos concluídos", f"{orders:,}".replace(",", "."))
    cards[2].metric("Ticket médio", brl(ticket))
    cards[3].metric("Clientes únicos", f"{customers:,}".replace(",", "."))
    cards[4].metric("Receita por cliente", brl(per_customer), help="Melhoria: receita concluída dividida pelos clientes únicos.")

    st.subheader("Receita por mês")
    monthly = metrics.monthly_revenue(sales, category)
    if monthly:
        chart_data = pd.DataFrame(monthly)
        fig = px.bar(
            chart_data,
            x="month",
            y="revenue",
            labels={"month": "Mês", "revenue": "Receita (R$)"},
            text_auto=".2s",
        )
        fig.update_traces(hovertemplate="%{x}<br>Receita: R$ %{y:,.2f}<extra></extra>")
        fig.update_layout(showlegend=False, xaxis_title="Mês", yaxis_title="Receita (R$)")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Não há pedidos concluídos para essa seleção.")

    with st.expander("Como os indicadores são calculados"):
        st.write("Receita, pedidos, ticket médio, clientes únicos, receita por mês e receita por cliente consideram somente pedidos concluídos. A taxa de cancelamento, disponível no chat, é calculada sobre todos os pedidos da seleção.")

else:
    st.title("Converse com os dados")
    st.write("Pergunte sobre receita, pedidos, ticket médio, clientes, cancelamentos ou receita mensal.")

    api_ready = bool(os.getenv("OPENROUTER_API_KEY", "").strip()) and os.getenv("OPENROUTER_API_KEY", "").strip() != "coloque_sua_chave_aqui"
    if not api_ready:
        st.info("O painel funciona sem chave. Para ativar o chat, copie `.env.example` para `.env` e configure sua chave do OpenRouter.")

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    for entry in st.session_state.chat_history:
        with st.chat_message(entry["role"]):
            st.markdown(entry["content"])

    question = st.chat_input("Ex.: Qual foi a receita de Tecnologia?")
    if question:
        previous_history = list(st.session_state.chat_history)
        st.session_state.chat_history.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            try:
                with st.spinner("Consultando as métricas..."):
                    answer = ask_data_pilot(question, sales, previous_history)
                st.markdown(answer)
                st.session_state.chat_history.append({"role": "assistant", "content": answer})
            except Exception as error:
                st.error(f"Não consegui consultar o OpenRouter: {error}")
