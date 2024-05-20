import re
from docx import Document
import json
from ruts import SentsExtractor, WordsExtractor
import re
from nltk.corpus import stopwords
from ruts import BasicStats
from ruts import ReadabilityStats
import language_tool_python
import spacy
from spacy.matcher import Matcher
import pandas as pd
import streamlit as st
import json 
from rapidfuzz import fuzz
from dotenv import dotenv_values, find_dotenv
from pydantic import BaseModel, Field
from typing import List
from llama_index.core.program import LLMTextCompletionProgram
from llama_index.core import ChatPromptTemplate
from llama_index.core.llms import ChatMessage
from llama_index.llms.anthropic import Anthropic





config = dotenv_values(find_dotenv(".c_env"))
OPENAI_API_KEY = config["ANTHROPIC_API_KEY"]
OPENAI_API_KEY1 = config['OPENAI_API_KEY']


def get_sents(cleaned_text):
    se = SentsExtractor(tokenizer=re.compile(r'\.|\:|;'))
    sents = se.extract(cleaned_text)
    proccesed_sents = []
    for sent in sents:
        sent = sent.strip()
        if len(sent) > 5:
              # Filter sentences with length greater than 5
            cleaned_sent = re.sub(r'\s+', ' ', sent.strip())  # Strip whitespace and replace multiple spaces with one
            proccesed_sents.append(cleaned_sent)

    return proccesed_sents


def find_legal_terms(sents , nlp):
    print("func launched")
    filename = 'C:/Users/PC/Documents/GitHub/lawtech-checker/src/updated_data.json'
    with open(filename, 'r' , encoding="utf8") as file:
        legal_terms = json.load(file)
    f = []
    for sent in sents:
        doc = nlp(sent)

        lemmatized = [token.lemma_ for token in doc]

        flattened_string = " ".join(lemmatized)
        for term , values   in legal_terms.items():
            term = ' '+term 
            c = fuzz.partial_ratio(term, flattened_string)
            if c > 97:
                a = {}
                a['term'] = term
                a['definition'] = values
                a['sent'] = sent
                a['score'] = c

                f.append(a)
            if len(f) > 30:
                print("func finished")
                return f
    return f

def cross_valid(data):
    print("CROSS VALID LAUNCED")
    class Difference_between_two_docs(BaseModel):
        """Simplified datamodel for cross validation."""

        context_diff: str | None = Field(description="If the sentence contains an error in term usage, a detailed explanation will be provided; otherwise, just output the word 'Correct'.") 
        error_found : bool | None = Field(description="True if term is used incorrectly ")
        #sent:str | None = Field(description="the sentence provided form the context")



    prompt = ChatPromptTemplate(
        message_templates=[
            ChatMessage(
                role="system",
                content=(
                    "You are an AI legal assistant tasked with cross validation of terminology terms used in a specific sentence . You are provided with a term , definition and the sentence where the term is used . You need to check if the term is used correctly in the sentence by analyzing both sentence and definition . All outputs must be in russian "
                ),
            ),
            ChatMessage(
                role="user",
                content=(
                    "Here are the term , definition and sentence : \n"
                    "------\n"
                    "{term}\n"
                    "------\n"
                    "{definition}\n"
                    "------\n"
                    "{sentence}\n"
                    "------\n"
                ),
            ),
        ]
    )


    llm = Anthropic(model="claude-3-haiku-20240307", api_key=OPENAI_API_KEY)

    program = LLMTextCompletionProgram.from_defaults(
        output_cls=Difference_between_two_docs,
        llm=llm,
        prompt=prompt,
        # verbose=True,
    )

    results = []
    cnt = 0
    for d in data :
        print(cnt)
        cnt = cnt + 1
        result_rag = program(term = d['term'] , definition= d['definition'], sentence = d['sent'])
        res = result_rag.dict()
        res['sent'] = d['sent']
        res['term'] = d['term']
        results.append(res)

    return results 


@st.cache_resource
def init_language_tool():
    print("TOOL LAUNCHED")
    tool = language_tool_python.LanguageTool('ru-RU')
    nlp = spacy.load("ru_core_news_sm")
    return tool, nlp


def check_grammar_errors(tool, cleaned_text):
    matches = tool.check(cleaned_text)
    errors = []
    for match in matches:
        sent = getattr(match, 'context')
        offset = getattr(match, 'offset')
        lent = getattr(match, 'errorLength')
        message = getattr(match, 'message')
        error = {}
        error['sentence'] = sent
        error['error_type'] = message
        error['start'] = offset
        error['end'] = offset + lent
        errors.append(error)

    return errors


def create_dataframe(errors):
    df = pd.DataFrame(errors)
    return df


def check_modal_expressions(nlp, cleaned_text):
    matcher = Matcher(nlp.vocab)

    phrases = [
        "Может быть", "Возможно", "Скорее всего", "Вероятно", "По-видимому",
        "Можно предположить", "Как бы то ни было",  "Можно ожидать",
        "Предположительно", "Будто бы", "Наверное", "Допустим", "Есть вероятность, что",
        "Не уверен, но", "Может случиться, что", "Пожалуй", "Как предполагается",
        "Судя по всему", "Следует ожидать", "Можно было бы предположить", "Если предположить",
        "Нет уверенности, что", "Вполне возможно", "Есть основания полагать", "Можно допустить",
        "Видимо", "Представляется возможным", "Кажется", "Похоже, что", "Может", "Допускается"
    ]
    for phrase in phrases:
        pattern = [{"LOWER": token.lower()} for token in phrase.split()]
        matcher.add(phrase, [pattern])

    doc = nlp(cleaned_text)
    matches = matcher(doc)
    results = []
    for match_id, start, end in matches:
        span = doc[start:end]
        results.append({
            'error_type': span.text,
            'start': span.start_char,
            'end': span.end_char
        })
    return results


def check_ambigious_expressions(nlp, cleaned_text):
    matcher = Matcher(nlp.vocab)

    phrases = [
        "Как правило", "В исключительных случаях", "Обычно", "В большинстве случаев",
        "По моему мнению", "возможно", "скорее всего", "В некоторых случаях",
        "Иногда", "Часто", "С другой стороны", "С одной стороны",
        "В определённых условиях", "Если говорить точнее", "Например", "Однако",
        "Вероятно", "Не исключено, что", "Как известно", "В идеальном случае", "По всей видимости",
        "Исходя из того, что",
        "За исключением случаев, когда",
        "Теоретически",
        "С точки зрения",
        "Соответственно",
        "В принципе",
        "По крайней мере",
        "Следует отметить",
        "Не без основания",
        "В частности",
        "По определённым причинам",
        "Как ни странно",
        "В целом",
        "Собственно говоря",
        "В зависимости от обстоятельств",
        "По данным источников"
    ]

    for phrase in phrases:
        pattern = [{"LOWER": token.lower()} for token in phrase.split()]
        matcher.add(phrase, [pattern])

    doc = nlp(cleaned_text)
    matches = matcher(doc)
    results = []
    for match_id, start, end in matches:
        span = doc[start:end]
        results.append({
            'error_type': span.text,
            'start': span.start_char,
            'end': span.end_char
        })
    return results


def highlight_errors2(text, errors):
    # Sort errors by their start position to handle them in order
    style_and_struct_errors = [
        "Некорректный формат даты",
        "Некорректный формат даты (DD.MM.YYYY)",
        "Нарушение нумерации статей",
        "Абзац начинается со строчной буквы",
        "Отсутствует заголовок или подзаголовок",
        "Начало абзаца с недопустимого символа",
        "Нарушение в начале абзаца. Абзац должен начинаться с заглавной буквы",
        "Нумерация статей нарушена",
        "Нарушена пунктуация пункта/подпункта",
        "Нарушена нумерация части",
        "Нарушение в начале абзаца. Абзац должен начинаться со строчной буквы"



    ]
    errors.sort(key=lambda x: x["start"])

    last_idx = 0  # Keep track of the last index processed
    parts = []  # Collect parts to be passed to annotated_text

    for error in errors:
        color = "#fea"
        # print("ERROR TYPE: ", error["error_type"])
        if error["error_type"] in style_and_struct_errors:
            color = "#fea"
        elif error["error_type"] == "Чрезмерно длинное предложение":
            color = "#afa"
        else:
            color = "#faa"
        # Add text before the error, if any
        if error["start"] == -1 or error["end"] == -1:
            continue
        if error["start"] > last_idx:
            parts.append(text[last_idx: error["start"]])

        # Extract the error text and add it with annotation
        error_text = text[error["start"]: error["end"]]
        # Use a fixed color, can be customized
        parts.append((error_text, error["error_type"], color))

        last_idx = error["end"]

    # Add any remaining text after the last error
    if last_idx < len(text):
        parts.append(text[last_idx:])

    # Call annotated_text with the collected parts
    return parts


def set_sent_length_threshold(cleaned_text, sents):
    stats = BasicStats(cleaned_text)
    a = stats.get_stats()
    threshold = a['n_words']/len(sents)
    threshold = threshold * 1.7

    return threshold


def check_long_sents(sents, threshold, cleaned_text):
    long_sents = []
    for sent in sents:
        try:
            sent = sent.strip()
            stats = BasicStats(sent)
            a = stats.get_stats()
            if a['n_words'] > threshold:
                sent_dict = {}
                sent_dict['sentence'] = sent
                sent_dict['error_type'] = "Чрезмерно длинное предложение"
                sent_dict['length'] = a['n_words']
                start_index = cleaned_text.find(sent)
                fin_index = start_index + len(sent)
                sent_dict['start'] = start_index 
                sent_dict['end'] = fin_index
                long_sents.append(sent_dict)
        except ValueError as e:
            print(f"Error: {e}")

    return long_sents


def get_readability_scores(cleaned_text):
    rs = ReadabilityStats(cleaned_text)
    a = rs.get_stats()

    return a['flesch_kincaid_grade']





