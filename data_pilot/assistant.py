"""Chat com chamadas de ferramentas para as métricas locais de vendas."""

from __future__ import annotations

import json
import os
from typing import Any, Callable

import pandas as pd
from openai import OpenAI

from data_pilot import metrics

SYSTEM_PROMPT = """Você é o Data Pilot, um assistente de análise de vendas.
Para qualquer pergunta sobre números ou vendas, chame a ferramenta adequada.
Use somente os resultados das ferramentas para afirmar valores; não estime nem
calcule números por conta própria. Explique o resultado em português, incluindo
o período quando a ferramenta retornar meses. Se a pergunta não puder ser
respondida pelas ferramentas, diga quais informações estão disponíveis.
Receita, pedidos, ticket médio, clientes únicos, receita mensal e receita por
cliente consideram pedidos concluídos. A taxa de cancelamento compara pedidos
cancelados ao total de pedidos no filtro informado.
"""


TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "get_total_revenue",
            "description": "Calcula a receita total de pedidos concluídos, opcionalmente filtrada por categoria.",
            "parameters": {
                "type": "object",
                "properties": {"category": {"type": ["string", "null"], "description": "Categoria para filtrar; use null para todas."}},
                "required": ["category"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_completed_orders",
            "description": "Conta pedidos concluídos únicos, opcionalmente filtrados por categoria.",
            "parameters": {
                "type": "object",
                "properties": {"category": {"type": ["string", "null"], "description": "Categoria para filtrar; use null para todas."}},
                "required": ["category"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_average_order_value",
            "description": "Calcula o ticket médio (receita concluída dividida por pedidos concluídos), opcionalmente por categoria.",
            "parameters": {
                "type": "object",
                "properties": {"category": {"type": ["string", "null"], "description": "Categoria para filtrar; use null para todas."}},
                "required": ["category"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_unique_customers",
            "description": "Conta clientes únicos com pedidos concluídos, opcionalmente por categoria.",
            "parameters": {
                "type": "object",
                "properties": {"category": {"type": ["string", "null"], "description": "Categoria para filtrar; use null para todas."}},
                "required": ["category"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_cancellation_rate",
            "description": "Calcula a porcentagem de pedidos cancelados sobre todos os pedidos, opcionalmente por categoria.",
            "parameters": {
                "type": "object",
                "properties": {"category": {"type": ["string", "null"], "description": "Categoria para filtrar; use null para todas."}},
                "required": ["category"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_revenue_per_customer",
            "description": "Calcula a receita média por cliente único com pedidos concluídos (melhoria do projeto), opcionalmente por categoria.",
            "parameters": {
                "type": "object",
                "properties": {"category": {"type": ["string", "null"], "description": "Categoria para filtrar; use null para todas."}},
                "required": ["category"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_monthly_revenue",
            "description": "Retorna a receita de pedidos concluídos agrupada por mês, opcionalmente por categoria.",
            "parameters": {
                "type": "object",
                "properties": {"category": {"type": ["string", "null"], "description": "Categoria para filtrar; use null para todas."}},
                "required": ["category"],
                "additionalProperties": False,
            },
        },
    },
]

FUNCTIONS: dict[str, Callable[..., Any]] = {
    "get_total_revenue": metrics.total_revenue,
    "get_completed_orders": metrics.completed_order_count,
    "get_average_order_value": metrics.average_order_value,
    "get_unique_customers": metrics.unique_customer_count,
    "get_cancellation_rate": metrics.cancellation_rate,
    "get_revenue_per_customer": metrics.revenue_per_customer,
    "get_monthly_revenue": metrics.monthly_revenue,
}


def _resolve_category(data: pd.DataFrame, requested: object) -> str | None:
    if requested is None or not str(requested).strip():
        return None
    category = str(requested).strip()
    match = next((value for value in data["category"].dropna().unique() if str(value).casefold() == category.casefold()), None)
    if match is None:
        available = ", ".join(sorted(data["category"].dropna().astype(str).unique()))
        raise ValueError(f"Categoria '{category}' não encontrada. Categorias disponíveis: {available}.")
    return str(match)


def _execute_tool(name: str, arguments_json: str, data: pd.DataFrame) -> dict[str, Any]:
    if name not in FUNCTIONS:
        return {"error": f"Ferramenta desconhecida: {name}"}
    try:
        arguments = json.loads(arguments_json or "{}")
        if not isinstance(arguments, dict):
            raise ValueError("Os parâmetros da ferramenta precisam ser um objeto JSON.")
        category = _resolve_category(data, arguments.get("category"))
        value = FUNCTIONS[name](data, category=category)
        return {"metric": name, "category": category or "Todas", "value": value}
    except (json.JSONDecodeError, TypeError, ValueError) as error:
        return {"error": str(error)}


def ask_data_pilot(
    question: str,
    data: pd.DataFrame,
    history: list[dict[str, str]] | None = None,
) -> str:
    """Pede ao modelo uma ferramenta e devolve a explicação do resultado."""
    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not api_key or api_key == "coloque_sua_chave_aqui":
        raise RuntimeError("Configure OPENROUTER_API_KEY no arquivo .env para usar o chat.")

    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=api_key,
        default_headers={
            "HTTP-Referer": "https://github.com/",
            "X-Title": "Data Pilot",
        },
    )
    model = os.getenv("OPENROUTER_MODEL", "openrouter/free").strip() or "openrouter/free"
    messages: list[dict[str, Any]] = [{"role": "system", "content": SYSTEM_PROMPT}]
    if history:
        messages.extend(history[-10:])
    messages.append({"role": "user", "content": question})

    first_response = client.chat.completions.create(
        model=model,
        messages=messages,
        tools=TOOLS,
        tool_choice="auto",
    )
    assistant_message = first_response.choices[0].message
    if not assistant_message.tool_calls:
        return assistant_message.content or "Não consegui identificar uma métrica para consultar."

    messages.append(assistant_message.model_dump(exclude_none=True))
    for tool_call in assistant_message.tool_calls:
        result = _execute_tool(tool_call.function.name, tool_call.function.arguments, data)
        messages.append(
            {
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(result, ensure_ascii=False),
            }
        )

    final_response = client.chat.completions.create(model=model, messages=messages)
    return final_response.choices[0].message.content or "A ferramenta calculou o resultado, mas o modelo não gerou uma explicação."
