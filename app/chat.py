"""
Chat tab of the Streamlit app: chat bubbles, example questions, and the cited
sources under each answer. The chat history lives in st.session_state, so each
browser tab has its own conversation.
"""
import streamlit as st

from llm import LLM_ERRORS
from rag.answer import get_answer

# Shown before the first question, so new users see what the app can do
EXAMPLES = [
    "What CSR news is there this week?",
    "Which companies funded education projects?",
    "What are the rules for unspent CSR money?",
    "Any recent health CSR initiatives?",
]


def show_source(source: dict) -> None:
    """One source line: number, title (linked for news), and small badges."""
    if source["type"] == "rules":
        st.markdown(f"**[{source['number']}]** {source['title']} · page {source['page']}  \n"
                    ":violet-badge[:material/gavel: CSR rules]")
    else:
        st.markdown(f"**[{source['number']}]** [{source['title']}]({source['link']})  \n"
                    f":blue-badge[:material/newspaper: News] :gray-badge[{source['sector']}] "
                    f":gray-badge[:material/calendar_today: {source['date']}]")


def show_answer(result: dict) -> None:
    """The answer text, a small info line, and the sources in an expander."""
    if result["answer"] in LLM_ERRORS:
        st.warning(result["answer"], icon=":material/cloud_off:")
        return
    st.markdown(result["answer"])
    info = f":material/timer: {result['time_taken']}s · {result['num_chunks']} sources"
    if result.get("auto_days"):
        info += f" · searched the last {result['auto_days']} days (your question mentions a time)"
    st.caption(info)
    if result["sources"]:
        with st.expander(f"Sources ({len(result['sources'])})", icon=":material/library_books:"):
            for source in result["sources"]:
                show_source(source)


def show_history(messages: list) -> None:
    """Redraw the conversation so far (Streamlit reruns the script on every click)."""
    for message in messages:
        if message["role"] == "user":
            with st.chat_message("user"):
                st.markdown(message["content"])
        else:
            with st.chat_message("assistant", avatar=":material/eco:"):
                show_answer(message["result"])


def chat_tab(days: int, sector: str) -> None:
    """Conversation area with the input box at the bottom."""
    messages = st.session_state.setdefault("messages", [])
    conversation = st.container()  # filled first, so the input box stays below it
    question = st.chat_input("Ask about CSR news or CSR rules in India")

    with conversation:
        if not messages:
            question = show_examples(question)
        show_history(messages)
        if question:
            ask(question, days, sector, messages)
    if messages:
        st.button("Clear chat", icon=":material/delete_sweep:", type="tertiary",
                  on_click=clear_chat)


def show_examples(question: str) -> str:
    """Example-question chips for an empty chat. Returns the typed or picked question."""
    examples = st.empty()  # a slot we can clear once a question is asked
    with examples.container():
        st.caption("Try one of these, or type your own question below.")
        picked = st.pills("Example questions", EXAMPLES, key="example",
                          label_visibility="collapsed")
    question = question or picked
    if question:
        examples.empty()
    return question


def clear_chat() -> None:
    """Start over. Also unselect the example chip, or it would be asked again."""
    st.session_state.messages = []
    st.session_state.example = None


def ask(question: str, days: int, sector: str, messages: list) -> None:
    """Show the question, get the answer from the RAG pipeline, and save both."""
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant", avatar=":material/eco:"):
        with st.spinner("Searching the news and writing an answer..."):
            result = get_answer(question, days=days, sector=sector)
        show_answer(result)
    messages.append({"role": "user", "content": question})
    messages.append({"role": "assistant", "result": result})
