import streamlit as st
import hmac

st.set_page_config(
    page_title="AI Система для Юридической Поддержки",
    page_icon="📑",
    layout="wide",
    initial_sidebar_state="expanded",
)


# st.write("# AI Система для Юридической Поддержки")

# st.sidebar.success("Выберите функционал выше.")

# st.markdown(
#     """
#     ## Описание
#     Это приложение представляет собой AI систему для юридической поддержки.
#     Вы можете ввести свой вопрос/иск и получить категорию дела, вероятность полного/частичного удовлетворения и ответ ИИ по вашему делу.
    
# """
# )
if "username_in" not in st.session_state:
    st.session_state.username_in = ''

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
            st.session_state.username_in = st.session_state["username"]
            del st.session_state["password"]  # Don't store the username or password.
            del st.session_state["username"]
        else:
            st.session_state["password_correct"] = False

    # Return True if the username + password is validated.
    if st.session_state.get("password_correct", False):
        # st.session_state.logged_in = True
        return True

    # Show inputs for username + password.
    login_form()
    if "password_correct" in st.session_state:
        col1, col2, col3 = st.columns(3)
        with col2:
            st.error("Неправильный пароль или имя пользователя!")
    return False

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "logged_out_clicked" not in st.session_state:
    st.session_state.logged_out_clicked = False

def login():
    if check_password():
        st.session_state.logged_in = True
        st.rerun()

def logout():
    if st.button("Выйти"):
        st.session_state.logged_out_clicked = True
        st.session_state.logged_in = False
        st.session_state["password_correct"] = False
        st.rerun()

# if not check_password():
#     st.stop()

login_page = st.Page(login, title="Log in", icon=":material/login:")
logout_page = st.Page(logout, title="Log out", icon=":material/logout:")

moodule1 = st.Page(
    "1_📊_Модуль_проверки_юр_техники.py", title="Модуль проверки юр техники", icon=":material/dashboard:", default=True
)
moodule2 = st.Page("2_📁_Модуль_анализа_судебных_дел.py", title="Модуль анализа судебных дел", icon=":material/bug_report:")
moodule3 = st.Page(
    "3_💼_Модуль_юр_экспертизы.py", title="Модуль юр экспертизы", icon=":material/notification_important:"
)

moodule4 = st.Page("4_🗂️_Модуль_загрузки_документов_в_базу_знаний.py", title="Модуль загрузки документов в базу знаний", icon=":material/search:")
moodule5 = st.Page("5_📑_Модуль_тэгирования_и_сопостовления_с_Конституцией.py", title="Модуль тэгирования и сопостовления с Конституцией", icon=":material/history:")

if st.session_state.logged_in:
    if st.session_state.username_in == 'Institut' or st.session_state.username_in == 'Institut2':
        pg = st.navigation(
            {
                "Аккауннт": [logout_page],
                "Основные модули": [moodule1],
            }
        )
    else:
        pg = st.navigation(
            {
                "Аккауннт": [logout_page],
                "Основные модули": [moodule1, moodule2, moodule3, moodule5],
                "Инструменты": [moodule4],
            }
        )
else:
    pg = st.navigation([login_page])

pg.run()
