import streamlit as st
from src import (
    display_pdf_view,
    remove_errors_from_patterns,
    find_footnotes,
    check_main_rules,
    correct_incorrectly_spaced_dates,
    find_incorrectly_spaced_dates,
    check_paragraphs_not_start_with_symbols,
    check_headers,
    check_paragraphs_start,
    check_article_numbering,
    find_incorrect_dates,
    highlight_errors,
    remove_footnotes,
    display_errors_with_streamlit,
    display_title_check_res,
    init_language_tool,
    get_sents,
    check_grammar_errors,
    create_dataframe,
    check_modal_expressions,
    check_ambigious_expressions,
    highlight_errors2,
    set_sent_length_threshold,
    check_long_sents,
    get_readability_scores,
    find_legal_terms,
    cross_valid,
    lawsuit_category_prob,
    answer_issue,
)
from typing import List
from engine.index import get_sub_question_query_engine
import asyncio

# from engine.const import LAW_NAMES_DICT
from llama_index.core.callbacks import CallbackManager
from llama_index.core import Settings
from langfuse.llama_index import LlamaIndexCallbackHandler
import json

# st.set_page_config(layout="wide")


# @st.cache_data
def load_dicts():
    # Specify the file path
    file_path_dict = "src/static/law_dicts.json"

    # Load the dictionaries from the JSON file
    with open(file_path_dict, "r", encoding="utf-8") as file:
        data_dict_map = json.load(file)

    # Extract the individual dictionaries
    LAW_DESCRIPTIONS_DICT = data_dict_map["LAW_DESCRIPTIONS_DICT"]
    LAW_NAMES_DICT = data_dict_map["LAW_NAMES_DICT"]

    return LAW_DESCRIPTIONS_DICT, LAW_NAMES_DICT


# Extract the individual dictionaries
LAW_DESCRIPTIONS_DICT, LAW_NAMES_DICT = load_dicts()

if "messages" not in st.session_state:
    st.session_state["messages"] = None
if "law_docs" not in st.session_state:
    st.session_state["law_docs"] = None
if "start_button" not in st.session_state:
    st.session_state["start_button"] = False
if "history" not in st.session_state:
    st.session_state.history = []
if "responses" not in st.session_state:
    st.session_state.responses = []
if "sub_query_engine_tool" not in st.session_state:
    st.session_state.sub_query_engine_tool = None


def reset_session_state():
    st.session_state["messages"] = None
    st.session_state["law_docs"] = None
    st.session_state["start_button"] = False
    st.session_state.history = []
    st.session_state.responses = []
    st.session_state.sub_query_engine_tool = None


LANGFUSE_PUBLIC_KEY = st.secrets["LANGFUSE_PUBLIC_KEY"]
LANGFUSE_SECRET_KEY = st.secrets["LANGFUSE_SECRET_KEY"]
LANGFUSE_HOST = st.secrets["LANGFUSE_HOST"]
LANGFUSE_SESSION_ID = st.secrets["LANGFUSE_SESSION_ID"]

do_not_instrument = st.secrets["INSTRUMENT_LLAMA"] == "false"
if not do_not_instrument:
    langfuse_callback_handler = LlamaIndexCallbackHandler(
        public_key=LANGFUSE_PUBLIC_KEY,
        secret_key=LANGFUSE_SECRET_KEY,
        host=LANGFUSE_HOST,
        session_id=LANGFUSE_SESSION_ID,
    )
    Settings.callback_manager = CallbackManager([langfuse_callback_handler])


async def doc_query(message: str, history: List[list], sub_query_engine):

    # with st.status("ИИ юрист анализирует вопрос..."):
    # st.write("Генерация подвопросов...")
    try:
        bot_message = await sub_query_engine.aquery(message)
    except ValueError as e:
        st.error(f"Ошибка: {e}")
        return

    # partial_message = ""
    # st.info("Анализ данных завершен.")
    # buffer = ""
    # seen_chunks = set()
    # try:
    #     async for text in bot_message.async_response_gen():
    #         buffer += text
    #         # Adjust this condition as needed
    #         if '.' in buffer or len(buffer) > 100:
    #             if buffer not in seen_chunks:
    #                 seen_chunks.add(buffer)
    #                 partial_message += buffer
    #                 buffer = ""
    #                 yield partial_message
    # except Exception as e:
    #     st.error(f"Ошибка при генерации ответа: {e}")
    #     return
    # partial_message = ""
    # st.write("Генерация финального ответа...")
    async for text in bot_message.async_response_gen():
        partial_message = text
        yield partial_message


# Main part

st.subheader("Модуль юр экспертизы", divider=True)

col1, col2 = st.columns(2)

with col1:
    st.session_state["law_docs"] = st.multiselect(
        "Выберите юр документы",
        list(LAW_NAMES_DICT.keys()),
        format_func=lambda x: LAW_NAMES_DICT[x],
        placeholder="Выберите юр документы",
    )
with col2:
    st.markdown(
        """ 
    <div style="margin-top: 28px;">
        </div>
    """,
        unsafe_allow_html=True,
    )

    start_buton = st.button(
        "Начать общение",
        type="primary",
        use_container_width=False,
        key="button1",
    )

if start_buton:
    st.session_state["start_button"] = True


if st.session_state["start_button"] and st.session_state["law_docs"] is not None:
    with st.status("Создаем ИИ агента..."):
        st.session_state.sub_query_engine_tool = get_sub_question_query_engine(
            list_of_collections=st.session_state["law_docs"], stream_response=True
        )
    # st.divider()
    st.caption("Чат с ИИ юристом")

    for user_msg, bot_msg in st.session_state.history:
        with st.chat_message("user"):
            st.write(user_msg)
        with st.chat_message("assistant"):
            st.write(bot_msg)

    prompt = st.chat_input("Введите ваш запрос")
    if prompt:
        with st.chat_message("user"):
            st.write(prompt)
        st.session_state.history.append((prompt, ""))

        history = st.session_state.history

        async def handle_response():
            response_gen = doc_query(
                prompt, history, st.session_state.sub_query_engine_tool
            )
            with st.chat_message("assistant"):
                result_container = st.empty()
                partial_response = ""
                with st.spinner("Поиск информации и генерация ответа..."):
                    async for response in response_gen:
                        partial_response += response
                        result_container.write(partial_response)
                        # st.session_state.responses.append(partial_response)

            st.session_state.history[-1] = (prompt, partial_response)

        asyncio.run(handle_response())

    # if st.button("Очистить 🗑️"):
    #     st.session_state.history = []
    #     st.session_state.responses = []
