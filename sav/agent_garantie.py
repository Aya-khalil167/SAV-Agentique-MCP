"""Agent vérificateur de garantie (LangGraph : LLM + ToolNode, outil local)."""
import asyncio
import sys

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool
from langchain_ollama import ChatOllama
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from sav import config as C
from sav.garantie import resume, verifier

SYSTEM_PROMPT = (
    "Tu es l'agent VÉRIFICATEUR DE GARANTIE d'un service après-vente.\n"
    "Pour toute demande de garantie, appelle l'outil `verifier_garantie` avec le numéro de série (format SN-1234). "
    "Si aucun numéro de série n'est fourni, demande-le au client.\n"
    "Recopie EXACTEMENT le statut renvoyé par l'outil (SOUS GARANTIE ou HORS GARANTIE) avec les dates. "
    "N'invente rien ; ne donne aucun conseil technique (ce n'est pas ton rôle). "
    "Réponds dans la langue de l'utilisateur."
)


@tool
def verifier_garantie(numero_serie: str) -> str:
    """Vérifie si un produit est sous garantie à partir de son numéro de série (ex. SN-1001).
    Renvoie le produit, la date d'achat, la durée, la date de fin et le statut."""
    return resume(verifier(numero_serie))


def create_garantie():
    """Graphe : START -> llm -> (tools -> llm)* -> END. Utilisé aussi par l'orchestrateur."""
    tools = [verifier_garantie]
    llm = ChatOllama(model=C.LLM_MODEL, temperature=0).bind_tools(tools)

    def call_llm(state: MessagesState):
        return {"messages": [llm.invoke([SystemMessage(content=SYSTEM_PROMPT)] + state["messages"])]}

    g = StateGraph(MessagesState)
    g.add_node("llm", call_llm)
    g.add_node("tools", ToolNode(tools))
    g.add_edge(START, "llm")
    g.add_conditional_edges("llm", tools_condition)
    g.add_edge("tools", "llm")
    return g.compile()


def _text(content) -> str:
    if isinstance(content, list):
        return "".join(b.get("text", "") for b in content if isinstance(b, dict))
    return content


async def ask(question: str) -> str:
    result = await create_garantie().ainvoke({"messages": [HumanMessage(content=question)]})
    for m in result["messages"]:
        for tc in getattr(m, "tool_calls", None) or []:
            print(f"[outil appelé] {tc['name']}({tc['args']})")
    return _text(result["messages"][-1].content)


if __name__ == "__main__":
    q = " ".join(sys.argv[1:]) or "Vérifie la garantie du produit SN-1001."
    print("\nRéponse :\n" + asyncio.run(ask(q)))
