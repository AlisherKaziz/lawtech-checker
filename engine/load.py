"""Load data functions."""
import os
from pathlib import Path
from typing import Dict
import streamlit as st

import chromadb
from llama_index.core import Settings, StorageContext, VectorStoreIndex

# from llama_parse import LlamaParse
from llama_index.embeddings.openai import OpenAIEmbedding
from llama_index.core.node_parser import SentenceWindowNodeParser
from llama_index.core import SimpleDirectoryReader
from llama_index.vector_stores.chroma import ChromaVectorStore


# global settings
OPENAI_API_KEY = st.secrets['OPENAI_API_KEY']
ANTHROPIC_API_KEY = st.secrets['ANTHROPIC_API_KEY']
CHROMA_HOST = st.secrets['CHROMA_HOST']

# If somebody can come up with better solution, do it
PROJECT_ROOT = Path(os.path.dirname(__file__)).parent
DATA_DIR = PROJECT_ROOT / ".." / "data" / "pdf" / "cleaned"


Settings.embed_model = OpenAIEmbedding(
    model="text-embedding-3-large",
    api_key=OPENAI_API_KEY,
)


def build_index(file_path, collection_name: str) -> Dict:
    """Builds index in LanceDB"""
    try:
        node_parser = SentenceWindowNodeParser.from_defaults(
            window_size=5,
            window_metadata_key="window",
            original_text_metadata_key="original_text",
        )

        reader = SimpleDirectoryReader(
            input_files=[file_path],
            required_exts=[".pdf"],
        )
        documents = reader.load_data()

        nodes = node_parser.get_nodes_from_documents(documents)

        remote_db = chromadb.HttpClient(host=CHROMA_HOST, port=8000)
        chroma_collection = remote_db.get_or_create_collection(collection_name)

        law_vector_store = ChromaVectorStore(
            chroma_collection=chroma_collection)
        law_storage_context = StorageContext.from_defaults(
            vector_store=law_vector_store)

        law_index = VectorStoreIndex(
            nodes,
            storage_context=law_storage_context,
            show_progress=True,
            embed_model=Settings.embed_model,
        )
        return {"message": "success!"}
    except Exception as e:
        return {"message": f"Error: {e}"}

    # return {"message": "success!"}


def build_indexes_from_dir() -> Dict:
    """Builds repo index in LanceDB"""
    node_parser = SentenceWindowNodeParser.from_defaults(
        window_size=5,
        window_metadata_key="window",
        original_text_metadata_key="original_text",
    )

    files = os.listdir(DATA_DIR)
    for file in files:
        if file.endswith(".pdf"):
            reader = SimpleDirectoryReader(
                input_files=[f"{DATA_DIR}/{file}"],
                required_exts=[".pdf"],
            )
            documents = reader.load_data()

            # documents = LlamaParse(
            #     result_type="markdown", api_key=LLAMA_CLOUD_API_KEY
            # ).load_data(f"{DATA_DIR}/{file}")

            nodes = node_parser.get_nodes_from_documents(documents)

            remote_db = chromadb.HttpClient(host=CHROMA_HOST, port=8000)
            chroma_collection = remote_db.get_or_create_collection(
                file.replace(".pdf", "") + "_cleaned"
            )

            law_vector_store = ChromaVectorStore(
                chroma_collection=chroma_collection)
            law_storage_context = StorageContext.from_defaults(
                vector_store=law_vector_store
            )

            law_index = VectorStoreIndex(
                nodes,
                storage_context=law_storage_context,
                show_progress=True,
                embed_model=Settings.embed_model,
            )

    return {"message": "success!"}
