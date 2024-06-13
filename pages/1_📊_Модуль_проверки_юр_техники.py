from io import StringIO
import streamlit as st
from annotated_text import annotated_text
import hmac

# import fitz
from src import (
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
)
from docx import Document
import streamlit_shadcn_ui as ui


st.set_page_config(
    page_title="Модуль проверки юридической техники",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Check password
# <img src="https://www.gov.kz/uploads/2024/3/29/1888dda3b7e55ac3e8965c41f1c60b18_original.1154074.png" alt="lock" width="100" height="100"/>


def check_password():
    """Returns `True` if the user had a correct password."""

    def login_form():
        """Form with widgets to collect user information"""
        col1, col2, col3 = st.columns(3)
        with col2:
            html_data = """
            <div style="text-align: center;">
            <h3>SMARTJUSTICE.KZ</h3>
            <p style="font-size:20px; font-weight:600">Авторизация</p>
            </div>
            """
            st.markdown(html_data, unsafe_allow_html=True)
            with st.form("Credentials"):
                st.text_input("Логин", key="username")
                st.text_input("Пароль", type="password", key="password")
                st.form_submit_button("Войти", on_click=password_entered)

    def password_entered():
        """Checks whether a password entered by the user is correct."""
        if st.session_state["username"] in st.secrets[
            "passwords"
        ] and hmac.compare_digest(
            st.session_state["password"],
            st.secrets.passwords[st.session_state["username"]],
        ):
            st.session_state["password_correct"] = True
            del st.session_state["password"]  # Don't store the username or password.
            del st.session_state["username"]
        else:
            st.session_state["password_correct"] = False

    # Return True if the username + password is validated.
    if st.session_state.get("password_correct", False):
        return True

    # Show inputs for username + password.
    login_form()
    if "password_correct" in st.session_state:
        st.error("😕 User not known or password incorrect")
    return False


if not check_password():
    st.stop()
# Check password end

tool, nlp = init_language_tool()

# Создание переменных session state
if "input_text" not in st.session_state:
    st.session_state["input_text"] = ""

if "output_text" not in st.session_state:
    st.session_state["output_text"] = ""

if "legal_terms" not in st.session_state:
    st.session_state["legal_terms"] = []

if "cross_valid_terms" not in st.session_state:
    st.session_state["cross_valid_terms"] = []

if "removed_patterns" not in st.session_state:
    st.session_state["removed_patterns"] = []

if "title_check_res" not in st.session_state:
    st.session_state["title_check_res"] = ""

if "errors_in_text" not in st.session_state:
    st.session_state["errors_in_text"] = []

if "output_text_with_errors" not in st.session_state:
    st.session_state["output_text_with_errors"] = []

if "sentences" not in st.session_state:
    st.session_state["sentences"] = []

if "grammar_errors_in_text" not in st.session_state:
    st.session_state["grammar_errors_in_text"] = []

if "sentence_length_threshold" not in st.session_state:
    st.session_state["sentence_length_threshold"] = None

if "long_sents_errors" not in st.session_state:
    st.session_state["long_sents_errors"] = []

if "modal_errors" not in st.session_state:
    st.session_state["modal_errors"] = []

if "ambg_errors" not in st.session_state:
    st.session_state["ambg_errors"] = []

if "flesch_index" not in st.session_state:
    st.session_state["flesch_index"] = None


# Functions


def reset_session_state():
    st.session_state["input_text"] = ""
    st.session_state["output_text"] = ""
    st.session_state["title_check_res"] = ""
    st.session_state["errors_in_text"] = []
    st.session_state["grammar_errors_in_text"] = []
    st.session_state["output_text_with_errors"] = []
    st.session_state["sentences"] = []
    st.session_state["sentence_length_threshold"] = None
    st.session_state["modal_errors"] = []
    st.session_state["flesch_index"] = None
    st.session_state["long_sents_errors"] = []
    st.session_state["legal_terms"] = []
    st.session_state["cross_valid_terms"] = []


def read_text_file(uploaded_file):
    stringio = StringIO(uploaded_file.getvalue().decode("utf-8"))
    # To read file as string:
    return stringio.read()


def extract_text_from_docx(docx_file):
    doc = Document(docx_file)
    full_text = []
    for para in doc.paragraphs:
        full_text.append(para.text)
    return "\n".join(full_text)


# Sidebar
with st.sidebar:
    st.title("Ввод данных")
    tab1, tab2 = st.tabs(["📁 Данные из файла", "📝 Ввести вручную"])
    with tab1:
        # Вкладка с загрузкой файла, выбором порога и кнопкой предсказания (вкладка 1)
        uploaded_file = st.file_uploader(
            # "txt", "pdf", "docx"
            "Выбрать DOCX файл",
            type=["docx"],
            on_change=reset_session_state,
        )
        if uploaded_file is not None:
            check_buton = st.button(
                "Проверить на ошибки",
                type="primary",
                use_container_width=True,
                key="button1",
            )
            if uploaded_file.name.endswith(".pdf"):
                # pdf_file = fitz.open(stream=uploaded_file.read())
                # for page in pdf_file:
                #     text = page.get_text("text")
                #     st.session_state["input_text"] += text
                st.session_state["input_text"] = read_text_file(uploaded_file)
            elif uploaded_file.name.endswith(".txt"):
                st.session_state["input_text"] = read_text_file(uploaded_file)
            else:
                st.session_state["input_text"] = extract_text_from_docx(uploaded_file)

            if check_buton:
                # Предсказание и сохранение в session state

                # st.session_state["errors_in_text"] = find_incorrectly_spaced_dates(
                #     st.session_state["input_text"]
                # )

                st.session_state["output_text"] = correct_incorrectly_spaced_dates(
                    st.session_state["input_text"]
                )

                # st.session_state["output_text"] = remove_footnotes(
                #     st.session_state["output_text"]
                # )

                st.session_state["removed_patterns"] = find_footnotes(
                    st.session_state["output_text"]
                )
                st.session_state["errors_in_text"] = find_incorrect_dates(
                    st.session_state["output_text"]
                )

                st.session_state["sentences"] = get_sents(
                    st.session_state["input_text"]
                )
                st.session_state["sentence_length_threshold"] = (
                    set_sent_length_threshold(
                        st.session_state["input_text"], st.session_state["sentences"]
                    )
                )

                # st.session_state["errors_in_text"] = st.session_state["errors_in_text"] + check_article_numbering(
                #     st.session_state["output_text"]
                # )
                # check_main_rules
                # st.session_state["errors_in_text"] = st.session_state["errors_in_text"] + check_main_rules(
                # st.session_state["output_text"]
                # )

                # check_paragraphs_start, check_headers
                # st.session_state["errors_in_text"] = st.session_state["errors_in_text"] + check_paragraphs_start(
                #     st.session_state["output_text"]
                # )
                # st.session_state["errors_in_text"] = st.session_state["errors_in_text"] + check_headers(
                #     st.session_state["output_text"]
                # )
                # error place
                # check_paragraphs_not_start_with_symbols

                # st.session_state["errors_in_text"] = st.session_state["errors_in_text"] + check_paragraphs_not_start_with_symbols(
                # st.session_state["output_text"]
                # )
                # st.session_state["errors_in_text"] = remove_errors_from_patterns(
                #     st.session_state["errors_in_text"], st.session_state["removed_patterns"])

                # uncomment this
                # st.session_state["title_check_res"] = title_check(
                #     st.session_state["input_text"][:1000])

# Main section start
# Основной блок
# st.image('https://miro.medium.com/v2/resize:fit:1400/1*WqId29D5dN_8DhiYQcHa2w.png', width=400)
st.subheader("Модуль проверки юридической техники", divider=True)
if uploaded_file is not None:
    if check_buton:
        with st.status("Проверка документа...", expanded=True) as status:
            st.write("Проверка на единства стиля и структуры документа...")
            st.session_state["errors_in_text"] = st.session_state[
                "errors_in_text"
            ] + check_main_rules(st.session_state["output_text"])
            st.session_state["errors_in_text"] = st.session_state[
                "errors_in_text"
            ] + check_paragraphs_not_start_with_symbols(st.session_state["output_text"])
            st.session_state["errors_in_text"] = remove_errors_from_patterns(
                st.session_state["errors_in_text"], st.session_state["removed_patterns"]
            )
            st.write("Проверка на грамматические и лексические ошибки...")
            st.session_state["grammar_errors_in_text"] = check_grammar_errors(
                tool, st.session_state["input_text"]
            )
            st.write("Выявление юридических терминов...")
            st.session_state["legal_terms"] = find_legal_terms(
                st.session_state["sentences"], nlp
            )

            st.write("Кросс-валидация выявленных терминов...")
            st.session_state["cross_valid_terms"] = cross_valid(
                st.session_state["legal_terms"]
            )

            st.write("Проверка чрезмерно длинных предложений...")
            st.session_state["long_sents_errors"] = check_long_sents(
                st.session_state["sentences"],
                st.session_state["sentence_length_threshold"],
                st.session_state["input_text"],
            )

            st.write("Анализ употребления модальных глаголов и конструкций...")
            st.session_state["modal_errors"] = check_modal_expressions(
                nlp, st.session_state["input_text"]
            )

            st.write(" Поиск неоднозначных конструкций, вводных слов и оговорок ...")
            st.session_state["ambg_errors"] = check_ambigious_expressions(
                nlp, st.session_state["input_text"]
            )
            # print("My errors", st.session_state["errors_in_text"])
            all_errors = (
                st.session_state["long_sents_errors"]
                + st.session_state["grammar_errors_in_text"]
                + st.session_state["errors_in_text"]
            )

            st.session_state["output_text_with_errors"] = highlight_errors2(
                st.session_state["output_text"], all_errors
            )
            st.write(" Оценка индекса читабельности ...")
            st.session_state["flesch_index"] = get_readability_scores(
                st.session_state["input_text"]
            )

# with st.expander("Описание проекта"):
#     st.write(
#         """
#     В данном проекте мы рассмотрим задачу прогнозирования оттока клиентов.
#     Для этого мы будем использовать датасет из открытых источников.
#     Датасет содержит информацию о клиентах, которые уже ушли или остались в компании.
#     Наша задача - построить модель, которая будет предсказывать отток клиентов.
#     """
#     )

if (
    st.session_state["output_text"] != ""
    and st.session_state["output_text_with_errors"] != []
):
    st.divider()
    st.subheader("Найденные ошибки:")
    total_errors = len(st.session_state["errors_in_text"])
    # First row with three columns
    col0, col1, col2, col7 = st.columns([1, 1, 1, 1])
    with col0:
        ui.metric_card(
            title="Количество грамматических-лексических ошибок",
            content=len(st.session_state["grammar_errors_in_text"]),
            description="",
            key="card0",
        )
    with col1:
        ui.metric_card(
            title="Количество ошибок по стилю и структуре",
            content=total_errors,
            description="",
            key="card1",
        )
    with col2:
        ui.metric_card(
            title="Индекс Флеша-Кинкейда",
            content=round(st.session_state["flesch_index"], 2),
            description="",
            key="card2",
        )
    with col7:
        if st.session_state["legal_terms"] != []:
            ui.metric_card(
                title="Количество найденных терминов",
                content=len(st.session_state["legal_terms"]),
                description="",
                key="card7",
            )

    # Second row with four columns
    col3, col4, col5, col6 = st.columns([1, 1, 1, 1])
    with col3:
        ui.metric_card(
            title="Количество модальных конструкций",
            content=len(st.session_state["modal_errors"]),
            description="",
            key="card3",
        )
    with col4:
        ui.metric_card(
            title="Количество неоднозначных выражений",
            content=len(st.session_state["ambg_errors"]),
            description="",
            key="card4",
        )
    with col5:
        ui.metric_card(
            title="Средняя длина предложений в документе",
            content=round(st.session_state["sentence_length_threshold"], 2),
            description="",
            key="card5",
        )
    with col6:
        if st.session_state["long_sents_errors"] is not None:
            ui.metric_card(
                title="Количество чрезмерно длинных предложений",
                content=len(st.session_state["long_sents_errors"]),
                description="",
                key="card6",
            )

    # col7 = st.columns([1])
    # with col7:
    #     if st.session_state["legal_terms"] != []:
    #         ui.metric_card(title="Количество найденных терминов",
    #                        content=len(st.session_state["legal_terms"]), description="", key="card7")

    tab1, tab2, tab6, tab3, tab4, tab5 = st.tabs(
        [
            "Грамматическая-лексическая проверка",
            "Контроль единства стиля и структуры документа",
            "Кросс-валидация терминов",
            "Модальные выражения",
            "Неоднозначные конструкции",
            "Чрезмерно длинные предложения",
        ]
    )

    with tab1:
        st.header("Грамматические и лексические ошибки ")
        if len(st.session_state["grammar_errors_in_text"]) > 0:
            df = create_dataframe(st.session_state["grammar_errors_in_text"])
            # AgGrid(df, key="grammar_errors", height=500, width=500)
            st.dataframe(df, use_container_width=True, hide_index=True)
            # print(df.shape)
        else:
            st.info("Ошибок не найдено!")
    with tab2:
        st.header("Контроль единства стиля и структуры ")
        if len(st.session_state["errors_in_text"]) > 0:
            display_errors_with_streamlit(st.session_state["errors_in_text"])
        else:
            st.info("Ошибок не найдено!")
    with tab6:
        st.header("Кросс-валидация терминов")
        if len(st.session_state["cross_valid_terms"]) > 0:
            df_cross_valid_terms = create_dataframe(
                st.session_state["cross_valid_terms"]
            )
            n_columns = {
                "context_diff": "Вывод/Объяснения",
                "error_found": "Результат",
                "sent": "Предложение",
                "term": "Термин",
            }
            df_cross_valid_terms = df_cross_valid_terms.rename(columns=n_columns)
            df_cross_valid_terms = df_cross_valid_terms[
                df_cross_valid_terms["Результат"] == True
            ]
            df_cross_valid_terms = df_cross_valid_terms[
                ["Предложение", "Термин", "Вывод/Объяснения"]
            ]
            st.dataframe(df_cross_valid_terms, use_container_width=True)
            # AgGrid(df_cross_valid_terms, key="cross_validation",
            #        height=500, width=500, columns_auto_size_mode=ColumnsAutoSizeMode.FIT_CONTENTS)
        else:
            st.info("Ошибок не найдено!")
    with tab3:
        st.header("Модальные конструкции и выражения ")
        if len(st.session_state["modal_errors"]) > 0:
            df_modal = create_dataframe(st.session_state["modal_errors"])
            value_counts = df_modal["error_type"].value_counts()
            st.bar_chart(value_counts)
        else:
            st.info("Ошибок не найдено!")
    with tab4:
        st.header("Неоднозначные фразы и выражения ")
        if len(st.session_state["ambg_errors"]) > 0:
            df_ambg = create_dataframe(st.session_state["ambg_errors"])
            value_counts = df_ambg["error_type"].value_counts()
            st.bar_chart(value_counts)
        else:
            st.info("Ошибок не найдено!")
    with tab5:
        st.header("Чрезмерно длинные предложения")
        if len(st.session_state["long_sents_errors"]) > 0:
            df_long_sents = create_dataframe(st.session_state["long_sents_errors"])
            # AgGrid(df_long_sents, key="long_sents", height=500, width=500)
            st.dataframe(df_long_sents, use_container_width=True, hide_index=True)
        else:
            st.info("Ошибок не найдено!")
    # st.json(st.session_state["errors_in_text"])

    # if st.session_state["title_check_res"] != "":
    #     st.divider()
    #     display_title_check_res(st.session_state["title_check_res"])
    #     st.divider()

    # col1, col2 = st.columns(2, gap="medium")
    # with col1:
    #     st.subheader("Входной текст")
    #     st.write(st.session_state["input_text"])
    #     # st.text_area("Входной текст",
    #     #              value=st.session_state["input_text"], height=400)
    # with col2:
    st.divider()
    st.subheader("Результат")
    # st.write(st.session_state['output_text'])
    annotated_text(*st.session_state["output_text_with_errors"])
