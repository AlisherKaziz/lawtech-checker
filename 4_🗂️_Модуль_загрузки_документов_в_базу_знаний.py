import streamlit as st
from typing import List
from engine.load import build_index
import os
import json

# st.set_page_config(layout="wide")

if "uploaded_file" not in st.session_state:
    st.session_state["uploaded_file"] = None
if "collection_name" not in st.session_state:
    st.session_state["collection_name"] = None
if "law_name" not in st.session_state:
    st.session_state["law_name"] = None
if "law_description" not in st.session_state:
    st.session_state["law_description"] = None
if "upload_button_clicked" not in st.session_state:
    st.session_state["upload_button_clicked"] = False
if "uploaded_successfully" not in st.session_state:
    st.session_state["uploaded_successfully"] = False
if "dict_law" not in st.session_state:
    st.session_state["dict_law"] = None

# Directory to save the uploaded PDF
save_directory = "data/uploaded_files"

# Function to save the uploaded file


def save_uploaded_file(uploaded_file, save_directory):
    # Create the save directory if it doesn't exist
    os.makedirs(save_directory, exist_ok=True)

    # Save the file
    with open(os.path.join(save_directory, uploaded_file.name), "wb") as f:
        f.write(uploaded_file.getbuffer())
    st.success(f"Файл успешно сохранен: {uploaded_file.name}")


# Specify the file path
file_path = "src/static/law_dicts.json"

# Load the existing data from the JSON file
with open(file_path, "r", encoding="utf-8") as file:
    st.session_state["dict_law"] = json.load(file)


def reset_session_state():
    st.session_state["uploaded_file"] = None
    st.session_state["collection_name"] = None
    st.session_state["law_name"] = None
    st.session_state["law_description"] = None
    st.session_state["upload_button_clicked"] = False
    st.session_state["uploaded_successfully"] = False


# Main part


st.subheader("Модуль загрузки документов в базу знаний", divider=True)

col1, col2 = st.columns(2)

with col1:
    st.session_state["uploaded_file"] = st.file_uploader(
        # "txt", "pdf", "docx"
        "Выбрать DOCX файл",
        type=["pdf"],
        on_change=reset_session_state,
    )


if st.session_state["uploaded_file"] is not None:
    st.caption("Введите дополнительные данные")
    col21, col22 = st.columns(2)
    with col21:
        st.session_state["collection_name"] = st.text_input(
            "Имя коллекции (eng)",
            placeholder="Например: Constitution_of_the_Republic_of_Kazakhstan",
            help="Имя коллекции должно быть уникальным, без пробелов и спецсимволов, на латинице и разделять слова нижним подчеркиванием",
        )
    with col22:
        st.session_state["law_name"] = st.text_input(
            "Имя документа (ru)",
            placeholder="Например: Конституция Республики Казахстан",
            help="Имя документа должно быть уникальным, можно использовать пробелы и спецсимволы, на кириллице",
        )

    st.session_state["law_description"] = st.text_area(
        "Описание документа (ru)",
        placeholder="Опишите документ максимально подробно и одним предложением",
        help="Описание документа поможет вам в дальнейшем быстро находить его в базе знаний",
    )

    if (
        len(st.session_state["collection_name"]) > 0
        and len(st.session_state["law_name"]) > 0
        and len(st.session_state["law_description"]) > 0
    ):
        upload_button = st.button(
            "Загрузить документ в базу знаний",
            type="primary",
            use_container_width=False,
            key="button1",
            disabled=st.session_state["uploaded_successfully"],
        )

        if upload_button:
            st.session_state["upload_button_clicked"] = True

if (
    st.session_state["upload_button_clicked"]
    and not st.session_state["uploaded_successfully"]
):
    with st.spinner("Сохранение файла..."):
        save_uploaded_file(st.session_state["uploaded_file"], save_directory)
    with st.spinner("Загрузка документа в базу знаний..."):
        res = build_index(
            save_directory + "/" + st.session_state["uploaded_file"].name,
            st.session_state["collection_name"],
        )
        if res["message"] == "success!":
            st.success("Документ успешно загружен в базу знаний")
            st.session_state["uploaded_successfully"] = True
            # delete file after upload

            os.remove(save_directory + "/" + st.session_state["uploaded_file"].name)
            # Add the new law to the dictionary
            st.session_state["dict_law"]["LAW_DESCRIPTIONS_DICT"].update(
                {
                    st.session_state["collection_name"]: st.session_state[
                        "law_description"
                    ]
                }
            )
            st.session_state["dict_law"]["LAW_NAMES_DICT"].update(
                {st.session_state["collection_name"]: st.session_state["law_name"]}
            )
            # Save the updated dictionary to the JSON file
            with open(file_path, "w", encoding="utf-8") as file:
                json.dump(
                    st.session_state["dict_law"], file, ensure_ascii=False, indent=4
                )
        else:
            st.error("Произошла ошибка при загрузке документа в базу знаний!")
            st.error(res["message"])
