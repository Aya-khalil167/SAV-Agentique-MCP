"""Interface Streamlit du SAV agentique : orchestrateur LangGraph + agents (MCP, RAG multimodal) .

Lancement :  streamlit run app.py
Le serveur MCP doit tourner dans un autre terminal :  python -m sav.mcp_server
"""
import asyncio
import os
import pathlib
import re
import tempfile

import streamlit as st

from sav.ingest_chroma import get_collections, ingest_pdf

st.set_page_config(page_title="SAV agentique", page_icon="🛠️", layout="wide")


def run_sav(question: str, photo):
    from sav.orchestrateur import ask as sav_ask   # import tardif : l'interface s'ouvre même sans Ollama
    img_path = None
    if photo:
        img_path = str(pathlib.Path(tempfile.gettempdir()) / photo.name)
        pathlib.Path(img_path).write_bytes(photo.getvalue())
    return asyncio.run(sav_ask(question, img_path))


def render_details(res: dict):
    called = [n for n, f in (("dépanneur", "need_depanneur"), ("garantie", "need_garantie")) if res.get(f)]
    st.caption("Agents appelés par l'orchestrateur : " + (", ".join(called) or "aucun"))
    if res.get("image_desc"):
        with st.expander("Description de l'image (modèle de vision)"):
            st.write(res["image_desc"])
    if res.get("rep_depanneur"):
        figs = re.findall(r"fichier : ([^\s)]+\.(?:png|jpg|jpeg))", res["rep_depanneur"])
        for p in dict.fromkeys(f for f in figs if os.path.exists(f)):
            st.image(p, caption=p, width=450)
        with st.expander("Détail — agent dépanneur (RAG multimodal via MCP)"):
            st.markdown(res["rep_depanneur"])
    if res.get("rep_garantie"):
        with st.expander("Détail — agent vérificateur de garantie"):
            st.markdown(res["rep_garantie"])


if "chat" not in st.session_state:
    st.session_state.chat = []

with st.sidebar:
    st.header("1. Documentation")
    pdf = st.file_uploader("Charger un PDF technique", type="pdf")
    if pdf and st.button("Indexer le document"):
        p = pathlib.Path(tempfile.gettempdir()) / pdf.name
        p.write_bytes(pdf.getvalue())
        with st.status("Indexation…") as s:
            stats = ingest_pdf(str(p), progress=lambda m: s.update(label=m))
        st.success(f"{stats['pages']} pages, {stats['tables']} tableaux, {stats['images']} images")
    try:
        col_text, col_img = get_collections()
        st.caption(f"Base ChromaDB : {col_text.count()} passages de texte, {col_img.count()} images")
    except Exception:
        st.caption("Base ChromaDB vide.")
    st.header("2. Photo (optionnel)")
    photo = st.file_uploader("Photo de l'appareil ou capture d'écran", type=["png", "jpg", "jpeg"])
    st.info("Le serveur MCP doit tourner : `python -m sav.mcp_server`")

st.title("🛠️ SAV agentique")
st.write("Posez une question technique ou de garantie (ex. « Mon appareil SN-1001 est en panne, est-il sous garantie ? »).")

for m in st.session_state.chat:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])
        if m.get("res"):
            render_details(m["res"])

if q := st.chat_input("Votre question"):
    st.session_state.chat.append({"role": "user", "content": q})
    with st.chat_message("user"):
        st.markdown(q)
    with st.chat_message("assistant"):
        with st.spinner("Les agents travaillent…"):
            try:
                res = run_sav(q, photo)
                ans = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", res["final"]).strip()
            except Exception as e:
                res, ans = None, (f"Erreur SAV : {e}\n\nVérifiez qu'Ollama est ouvert et que le serveur MCP tourne "
                                  "(`python -m sav.mcp_server`).")
        st.markdown(ans)
        if res:
            render_details(res)
    st.session_state.chat.append({"role": "assistant", "content": ans, "res": res})
