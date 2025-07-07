import os
from langchain_openai import OpenAIEmbeddings

def get_embedding_function():
    """
    Restituisce la funzione di embedding configurata.
    Utilizza OpenAI embeddings come default.
    """
    return OpenAIEmbeddings(openai_api_key=os.getenv("OPENAI_API_KEY"))
