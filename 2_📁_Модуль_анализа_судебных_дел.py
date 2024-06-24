import streamlit as st

# import fitz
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

# st.set_page_config(layout="wide")

if "lawsuit" not in st.session_state:
    st.session_state["lawsuit"] = ""
if "category" not in st.session_state:
    st.session_state["category"] = ""
if "full_grant_prob" not in st.session_state:
    st.session_state["full_grant_prob"] = None
if "part_grant_prob" not in st.session_state:
    st.session_state["part_grant_prob"] = None
if "decline_prob" not in st.session_state:
    st.session_state["decline_prob"] = None
if "res_category_prob" not in st.session_state:
    st.session_state["res_category_prob"] = None
if "legal_response" not in st.session_state:
    st.session_state["legal_response"] = None
if "similar_cases" not in st.session_state:
    st.session_state["similar_cases"] = None
if "selected_option" not in st.session_state:
    st.session_state["selected_option"] = None
if "list_cases" not in st.session_state:
    st.session_state["list_cases"] = None
if "analyze_button" not in st.session_state:
    st.session_state["analyze_button"] = False
if "ai_response" not in st.session_state:
    st.session_state["ai_response"] = None


def reset_session_state():
    st.session_state["lawsuit"] = ""
    st.session_state["decline_prob"] = None
    st.session_state["part_grant_prob"] = None
    st.session_state["category"] = ""
    st.session_state["full_grant_prob"] = None
    st.session_state["res_category_prob"] = None
    st.session_state["legal_response"] = None
    st.session_state["similar_cases"] = None
    st.session_state["selected_option"] = None
    st.session_state["list_cases"] = None
    st.session_state["analyze_button"] = False
    st.session_state["ai_response"] = None


st.subheader("Модуль анализа судебных дел", divider=True)

# on_change=reset_session_state
st.session_state["lawsuit"] = st.text_area(
    "Пожалуйста введите ваш вопрос/иск:",
    placeholder="Опишите свою ситуацию понятным и доступным языком и приведите все факты которые Вам известны",
)

check_buton = st.button(
    "Анализировать",
    type="primary",
    use_container_width=False,
    key="button1",
)

if check_buton:
    st.session_state["analyze_button"] = True


if st.session_state["analyze_button"] and st.session_state["lawsuit"] != "":
    # dict_df  = lawsuit_category_prob(st.session_state["lawsuit"])
    with st.spinner("Распознавание категорий и генерация ответа..."):
        st.session_state["res_category_prob"] = lawsuit_category_prob(
            st.session_state["lawsuit"]
        )
        # st.session_state["legal_response"] = answer_issue(
        #     st.session_state["lawsuit"], st.session_state["res_category_prob"])
        st.session_state["res_category_prob"] = create_dataframe(
            st.session_state["res_category_prob"]
        )
    st.divider()
    st.subheader("Результаты анализа")

    # ui.metric_card(title="Категория дела",
    #                 content=st.session_state["category"], description="", key="card0")

    renamed_columns = {
        "category": "Категория дела",
        "fully_granted_prob": "Вероятность полного одобрения",
        "partially_granted_prob": "Вероятность частичного одобрения",
        "denied_prob": "Вероятность отказа",
        "lawsuit_ids": "Похожие случаи",
    }
    st.session_state["res_category_prob"].rename(columns=renamed_columns, inplace=True)

    st.session_state["similar_cases"] = st.session_state["res_category_prob"][
        "Похожие случаи"
    ].tolist()

    st.session_state["res_category_prob"].drop(columns=["Похожие случаи"], inplace=True)
    st.table(st.session_state["res_category_prob"].round(decimals=2))

    st.divider()
    st.subheader("Ответ ИИ по вашему делу")

    if st.session_state["ai_response"] is None:
        st.session_state["ai_response"] = st.write_stream(
            answer_issue(
                st.session_state["lawsuit"], st.session_state["res_category_prob"]
            )
        )
    else:
        st.write(st.session_state["ai_response"])

    st.divider()
    st.subheader("Список похожих случаев")
    # badge_list_cases = []
    st.session_state["list_cases"] = []

    # st.session_state["list_cases"] = st.session_state["similar_cases"][0]
    if len(st.session_state["similar_cases"]) > 0:
        for case in st.session_state["similar_cases"][0]:
            st.session_state["list_cases"].append((str(case) + ".pdf"))

    # ui.badges(badge_list=badge_list_cases,
    #           class_name="flex gap-2", key="badges1")

    # on_change=on_select(st.session_state["selected_option"])

    if len(st.session_state["list_cases"]) > 0:
        st.session_state["selected_option"] = st.selectbox(
            "Список похожих дел:",
            st.session_state["list_cases"],
            index=None,
            placeholder="Выберите документ дела",
            format_func=lambda x: f"Дело №{x.split('.')[0]}",
        )
        # print(st.session_state["selected_option"])
        display_pdf_view(st.session_state["selected_option"])
    else:
        st.info("Похожих дел не обнаружено!")

    # col1, col2, col7 = st.columns([1, 1, 1])
    # with col1:
    #     ui.metric_card(title="Вероятность полного одобрения",
    #                 content=round(st.session_state["full_grant_prob"] ,2), description="", key="card1")
    # with col2:
    #     ui.metric_card(title="Вероятность частичного одобрения",
    #                 content=round(st.session_state["part_grant_prob"],2), description="", key="card2")
    # with col7:
    #         ui.metric_card(title="Вероятность отказа",
    #                     content=round(st.session_state["decline_prob"], 2) ,description="", key="card7")
