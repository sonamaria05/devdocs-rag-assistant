"""
query_engine.py

Hybrid RAG:
- Semantic retrieval from ChromaDB
- BM25 keyword retrieval rebuilt from source documents
- QueryFusion merges both
- Ollama generates the final answer
"""

import chromadb

from llama_index.core import (
    VectorStoreIndex,
    Settings,
    SimpleDirectoryReader,
)

from llama_index.core.retrievers import QueryFusionRetriever
from llama_index.retrievers.bm25 import BM25Retriever
from llama_index.vector_stores.chroma import ChromaVectorStore
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.llms.google_genai import GoogleGenAI
import streamlit as st
from llama_index.core.query_engine import RetrieverQueryEngine

STORAGE_DIR = "storage"
COLLECTION_NAME = "requests_knowledge_base"

DATA_DIRS = [
    "data/docs",
    "data/issues",
]

EMBED_MODEL_NAME = "BAAI/bge-small-en-v1.5"
GEMINI_MODEL = "gemini-2.5-flash-lite"

TOP_K = 5


def load_all_documents():
    docs = []

    for directory in DATA_DIRS:
        reader = SimpleDirectoryReader(input_dir=directory)
        docs.extend(reader.load_data())

    return docs


def load_query_engine():

    embed_model = HuggingFaceEmbedding(
        model_name=EMBED_MODEL_NAME
    )

    Settings.embed_model = embed_model

    llm = GoogleGenAI(
    model=GEMINI_MODEL,
    api_key=st.secrets["GOOGLE_API_KEY"],
    )

    Settings.llm = llm

    chroma_client = chromadb.PersistentClient(
        path=STORAGE_DIR
    )

    chroma_collection = chroma_client.get_or_create_collection(
        COLLECTION_NAME
    )

    vector_store = ChromaVectorStore(
        chroma_collection=chroma_collection
    )

    index = VectorStoreIndex.from_vector_store(
        vector_store=vector_store
    )

    # Semantic retriever
    vector_retriever = index.as_retriever(
        similarity_top_k=TOP_K
    )

    # Build BM25 index from original documents
    documents = load_all_documents()

    temp_index = VectorStoreIndex.from_documents(
        documents,
        embed_model=embed_model,
    )

    all_nodes = list(temp_index.docstore.docs.values())

    bm25_retriever = BM25Retriever.from_defaults(
        nodes=all_nodes,
        similarity_top_k=TOP_K,
    )

    hybrid_retriever = QueryFusionRetriever(
        retrievers=[
            vector_retriever,
            bm25_retriever,
        ],
        similarity_top_k=TOP_K,
        num_queries=1,
        mode="reciprocal_rerank",
        use_async=False,
    )

    query_engine = RetrieverQueryEngine.from_args(
    retriever=hybrid_retriever,
    llm=llm,
    )

    return query_engine


def ask(query_engine, question):

    response = query_engine.query(question)

    answer_text = str(response)

    sources = []

    for node in response.source_nodes:

        filename = node.node.metadata.get(
            "file_name",
            "unknown source",
        )

        if filename not in sources:
            sources.append(filename)

    return answer_text, sources


def main():

    print("Loading hybrid query engine...")

    query_engine = load_query_engine()

    print("Ready! Ask a question.\n")

    while True:

        question = input("Your question: ").strip()

        if question.lower() in ("quit", "exit"):
            break

        if not question:
            continue

        answer, sources = ask(query_engine, question)

        print("\n--- ANSWER ---")
        print(answer)

        print("\n--- SOURCES ---")

        for source in sources:
            print(f" - {source}")

        print()


if __name__ == "__main__":
    main()