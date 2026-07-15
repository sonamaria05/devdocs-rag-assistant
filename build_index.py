"""
build_index.py
Reads every file in data/docs/ and data/issues/, splits them into chunks,
converts each chunk into an embedding using a local (free) model, and
stores everything in a local ChromaDB database inside storage/

Run:
    python build_index.py
"""

import chromadb
from llama_index.core import (
    SimpleDirectoryReader,
    VectorStoreIndex,
    StorageContext,
    Settings,
)
from llama_index.vector_stores.chroma import ChromaVectorStore
from llama_index.embeddings.huggingface import HuggingFaceEmbedding

DATA_DIRS = ["data/docs", "data/issues"]
STORAGE_DIR = "storage"
COLLECTION_NAME = "requests_knowledge_base"

EMBED_MODEL_NAME = "BAAI/bge-small-en-v1.5"


def load_all_documents(data_dirs):
    all_docs = []

    for directory in data_dirs:
        reader = SimpleDirectoryReader(input_dir=directory)
        docs = reader.load_data()
        all_docs.extend(docs)

    return all_docs


def main():
    print("Loading local embedding model...")
    embed_model = HuggingFaceEmbedding(model_name=EMBED_MODEL_NAME)

    Settings.embed_model = embed_model
    Settings.llm = None

    print("Reading documents...")
    documents = load_all_documents(DATA_DIRS)

    print(f"Loaded {len(documents)} documents.")

    chroma_client = chromadb.PersistentClient(path=STORAGE_DIR)

    chroma_collection = chroma_client.get_or_create_collection(
        COLLECTION_NAME
    )

    vector_store = ChromaVectorStore(chroma_collection=chroma_collection)

    storage_context = StorageContext.from_defaults(
        vector_store=vector_store,
    )

    print("Building index...")

    VectorStoreIndex.from_documents(
        documents,
        storage_context=storage_context,
        show_progress=True,
    )

    print(f"\nDone. Index saved in '{STORAGE_DIR}/' with {len(documents)} documents.")
    print("You can now run query_engine.py or app.py to ask questions.")


if __name__ == "__main__":
    main()