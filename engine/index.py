"""Index and engines generation functions."""

import os
import re
import requests
import pandas as pd
from typing import List
from pydantic import Field, BaseModel
import streamlit as st
import chromadb
import json
from engine.prompts import (
    SUB_QUESTION_TEXT_QA_HAIKU_PROMPT,
    RAG_CHAT_HAIKU_PROMPT,
    QUESTION_GEN_PROMPT,
    TAGGING_PROGRAM_PROMPT,
    TAGGING_TWO_LAWS,
)

from llama_index.core import Settings, VectorStoreIndex

from llama_index.embeddings.openai import OpenAIEmbedding
from llama_index.program.openai import OpenAIPydanticProgram

# from llama_index.llms.anthropic import Anthropic
from llama_index.llms.openai import OpenAI
from llama_index.vector_stores.chroma import ChromaVectorStore
from llama_index.core.postprocessor import MetadataReplacementPostProcessor
from llama_index.postprocessor.colbert_rerank import ColbertRerank
from llama_index.core.tools import QueryEngineTool, ToolMetadata
from llama_index.core.query_engine import SubQuestionQueryEngine
from llama_index.core import get_response_synthesizer
from llama_index.core import PromptTemplate
from llama_index.core.output_parsers import PydanticOutputParser

from llama_index.core.query_pipeline import (
    QueryPipeline as QP,
    Link,
    InputComponent,
)

from engine.models import LawMetaData, LawComparison, LawRelation

# from engine.const import LAW_DESCRIPTIONS_DICT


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


def split_articles(text):
    articles = text.split("\nСтатья")
    articles = [f"Статья{article}" for article in articles if article.strip()]

    # Remove the first empty entry
    if articles[0].strip() == "Статья":
        articles.pop(0)

    return articles


# Extract the individual dictionaries
LAW_DESCRIPTIONS_DICT, LAW_NAMES_DICT = load_dicts()

# global default
OPENAI_API_KEY = st.secrets["OPENAI_API_KEY"]
ANTHROPIC_API_KEY = st.secrets["ANTHROPIC_API_KEY"]
CHROMA_HOST = st.secrets["CHROMA_HOST"]


Settings.embed_model = OpenAIEmbedding(
    model="text-embedding-3-large",
    api_key=OPENAI_API_KEY,
)
# Settings.llm = Anthropic(
#     model="claude-3-opus-20240229", api_key=ANTHROPIC_API_KEY, max_tokens=4096
# )

# gpt-4o,
Settings.llm = OpenAI(model="gpt-4o", api_key=OPENAI_API_KEY, temperature=0.1)


@st.cache_resource
def get_sub_question_query_engine(
    list_of_collections: List[str],
    stream_response: bool = Field(
        default=False, description="Param for frontend, by default is False"
    ),
):
    """Builds a sub question query engine for law"""
    # logger = logging.getLogger("uvicorn")
    # logger.info("Connecting to Chroma DB...")
    print("Connecting to Chroma DB...")
    print("List of collections: ", list_of_collections)
    remote_db = chromadb.HttpClient(host=CHROMA_HOST, port=8000)
    # law_table_names = remote_db.list_collections()
    # logger.info("Connected.")

    colbert_reranker = ColbertRerank(
        top_n=5,
        model="colbert-ir/colbertv2.0",
        tokenizer="colbert-ir/colbertv2.0",
        keep_retrieval_score=False,
    )

    # logger.info("Building indexes.")
    query_tools = []
    for count, law_table in enumerate(list_of_collections):
        chroma_collection = remote_db.get_or_create_collection(law_table)
        vector_store = ChromaVectorStore(chroma_collection=chroma_collection)

        index = VectorStoreIndex.from_vector_store(vector_store)

        query_engine = index.as_query_engine(
            similarity_top_k=10,
            text_qa_template=RAG_CHAT_HAIKU_PROMPT,
            node_postprocessors=[
                MetadataReplacementPostProcessor(target_metadata_key="window"),
                colbert_reranker,
            ],
        )

        # Named tool with int but desc uses collection name.
        # law_summary = f"Useful for any questions related to {law_table} law."
        law_summary = LAW_DESCRIPTIONS_DICT.get(
            law_table, f"Useful for any questions related to {law_table} law."
        )
        query_tool = QueryEngineTool(
            query_engine=query_engine,
            metadata=ToolMetadata(
                name=f"tool_{count}",
                description=law_summary,
            ),
        )
        query_tools.append(query_tool)

    synth = get_response_synthesizer(streaming=stream_response)
    sub_query_engine = SubQuestionQueryEngine.from_defaults(
        query_engine_tools=query_tools,
        llm=Settings.llm,
        response_synthesizer=synth,
        verbose=True,
        use_async=True,
    )
    # logger.info("Success.")

    sub_query_engine.update_prompts(
        {
            "response_synthesizer:text_qa_template": SUB_QUESTION_TEXT_QA_HAIKU_PROMPT,
            "question_gen:question_gen_prompt": QUESTION_GEN_PROMPT,
        }
    )

    return sub_query_engine


def tag_law(input_law_link: str):
    """
    Tags articles of a law document with metadata using AI.

    This function fetches the content of a law document from a given URL,
    splits it into articles, and then uses an AI model to tag each article
    with metadata.

    Args:
        input_law_link (str): The URL link to the law document.

    Returns:
        List[Dict]: A list of dictionaries, where each dictionary contains
        the tagged metadata for an article.

    Raises:
        Exception: If there's an error in processing any article.

    Note:
        - Uses jina.ai to transform the URL into markdown text.
        - Requires an OpenAI API key to be set in the environment.
        - Any articles that fail to process are added to a 'bad_results' list
          (not returned, but printed to console).
    """
    # using jina.ai to transform url link into markdown text
    input_law = requests.get(url=f"https://r.jina.ai/{input_law_link}", timeout=30)
    # Run the function and print each article
    articles = split_articles(input_law.text)

    program = OpenAIPydanticProgram.from_defaults(
        output_cls=LawMetaData,
        llm=Settings.llm,
        prompt=TAGGING_PROGRAM_PROMPT,
        # verbose=True,
    )

    results = []
    bad_results = []
    for doc in articles:
        try:
            tagged_doc = program(law_text_content=doc).dict()
            results.append(tagged_doc)
        except Exception as e:
            print(f"error{e}")
            bad_results.append(tagged_doc)

    return results


def comapre_law(input_law_link: str, output_parser_model: BaseModel):
    """
    Compares two laws for relations and differences.

    This function takes a link to a law document, tags it, and then compares
    it with a pre-tagged constitution. The comparison is done using an AI model
    that analyzes the relations and differences between the two laws.

    Args:
        input_law_link (str): The URL link to the input law document.
        output_parser_model (BaseModel): A Pydantic model class that defines
            the structure of the output for the comparison.

    Returns:
        pd.DataFrame: A DataFrame containing the original input law data
        along with the comparison results.

    Note:
        - Requires a pre-tagged constitution CSV file at "data/csv/constitution_tagged.csv".
        - Uses OpenAI's API for the comparison, so an API key must be set.
        - The output structure depends on the provided output_parser_model.
    """
    file_path = "data/csv/constitution_tagged.csv"
    tagged_constitution_df = pd.read_csv(file_path, sep=",")

    tagged_input_law = tag_law(input_law_link=input_law_link)
    tagged_law_input_df = pd.DataFrame(tagged_input_law)

    # Rename columns
    # tagged_constitution_df.columns = [
    #     f"{col}_constitution" for col in tagged_constitution_df.columns
    # ]
    # tagged_law_input_df.columns = [
    #     f"{col}_input_law" for col in tagged_law_input_df.columns
    # ]

    markdown_constitution = tagged_constitution_df.to_markdown()
    # fill empty strings
    df_filled = tagged_law_input_df.replace("", "Не указана.")

    comparison_program = OpenAIPydanticProgram.from_defaults(
        output_cls=output_parser_model,
        llm=Settings.llm,
        prompt=TAGGING_TWO_LAWS,
        # verbose=True,
    )

    new_rows = []

    for index, row in df_filled.iterrows():
        # Convert the row to a markdown string
        markdown_input_article = row.to_markdown(tablefmt="grid")
        # Process the markdown to create a Pydantic model
        processed_data = comparison_program(
            law_text_content_1=markdown_constitution,
            law_text_content_2=markdown_input_article,
        )
        # Convert the Pydantic model to a dictionary and merge with the original row
        new_row = row.to_dict()
        new_row.update(processed_data.dict())
        new_rows.append(new_row)

    new_tagged_df = pd.DataFrame(new_rows)

    return new_tagged_df
