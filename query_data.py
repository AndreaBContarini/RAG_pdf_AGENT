import argparse
import os
import re
from langchain_core.prompts import ChatPromptTemplate
from get_embedding_function import get_embedding_function
from supabase_config import SupabaseConfig
from langchain_openai import ChatOpenAI
from langchain_groq import ChatGroq

# Costanti di configurazione
SIMILARITY_SEARCH_K = 5
PROMPT_TEMPLATE = """
Rispondi alla domanda basandoti solo sul seguente contesto:

{context}

---

Rispondi alla domanda basandoti sul contesto sopra: {question}
"""

# LLM selection

def is_simple_query(query_text: str) -> bool:
    """
    Determina se una query è semplice e può essere gestita da Groq
    per ridurre i costi di OpenAI
    """
    # Query molto brevi (meno di 50 caratteri)
    if len(query_text) < 50:
        return True
    
    # Query che contengono parole chiave semplici
    simple_keywords = [
        'cosa', 'chi', 'quando', 'dove', 'quanto', 'quanti', 'quale',
        'come si chiama', 'quale è', 'definizione', 'significato',
        'regola', 'regole', 'punto', 'punti', 'costo', 'prezzo',
        'numero', 'quantità', 'tempo', 'durata', 'lunghezza'
    ]
    
    query_lower = query_text.lower()
    for keyword in simple_keywords:
        if keyword in query_lower:
            return True
    
    # Query che iniziano con domande semplici
    simple_patterns = [
        r'^quanti\b',
        r'^quanto\b', 
        r'^quale\b',
        r'^cosa\b',
        r'^chi\b',
        r'^dove\b',
        r'^quando\b',
        r'^come si chiama\b',
        r'^definizione\b',
        r'^significato\b'
    ]
    
    for pattern in simple_patterns:
        if re.search(pattern, query_lower):
            return True
    
    # Query che contengono solo una domanda semplice
    if query_lower.count('?') == 1 and len(query_text.split()) < 10:
        return True
    
    return False

def get_llm_function(provider=None, model=None):
    if provider == 'groq':
        return get_groq_llm(model)
    elif provider == 'openai':
        return get_openai_llm(model)
    # Priorità: OpenAI > Groq
    try:
        return get_openai_llm(model)
    except Exception:
        return get_groq_llm(model)

def get_openai_llm(model=None):
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise Exception("OPENAI_API_KEY non configurato")
    model_name = model or os.getenv("OPENAI_MODEL", "gpt-4")
    temperature = float(os.getenv("OPENAI_TEMPERATURE", "0.1"))
    return ChatOpenAI(openai_api_key=api_key, model=model_name, temperature=temperature)

def get_groq_llm(model=None):
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise Exception("GROQ_API_KEY non configurato")
    model_name = model or os.getenv("GROQ_MODEL", "llama3-8b-8192")
    temperature = float(os.getenv("GROQ_TEMPERATURE", "0.1"))
    return ChatGroq(groq_api_key=api_key, model_name=model_name, temperature=temperature)

def get_simple_query_llm():
    groq_key = os.getenv("GROQ_API_KEY")
    if groq_key:
        try:
            return get_groq_llm("llama3-8b-8192")
        except Exception:
            pass
    return get_openai_llm("gpt-3.5-turbo")

def get_appropriate_llm(query_text: str):
    """
    Sceglie il LLM appropriato basandosi sulla complessità della query
    """
    if is_simple_query(query_text):
        print("⚡ Query semplice rilevata - utilizzo Groq per risparmiare costi")
        return get_simple_query_llm()
    else:
        print("🤖 Query complessa rilevata - utilizzo OpenAI GPT-4")
        return get_llm_function()

def main():
    # Create CLI.
    parser = argparse.ArgumentParser()
    parser.add_argument("query_text", type=str, help="Il testo della query.")
    parser.add_argument("--force-openai", action="store_true", help="Forza l'uso di OpenAI anche per query semplici")
    parser.add_argument("--force-groq", action="store_true", help="Forza l'uso di Groq anche per query complesse")
    args = parser.parse_args()
    query_text = args.query_text
    query_rag(query_text, force_openai=args.force_openai, force_groq=args.force_groq)

def query_rag(query_text: str, force_openai: bool = False, force_groq: bool = False):
    try:
        # Initialize Supabase configuration
        supabase_config = SupabaseConfig()

        # Prepare the DB.
        embedding_function = get_embedding_function()
        vector_store = supabase_config.get_vector_store(embedding_function)

        # Search the DB.
        results = vector_store.similarity_search(query_text, k=SIMILARITY_SEARCH_K)

        context_text = "\n\n---\n\n".join([doc.page_content for doc in results])
        prompt_template = ChatPromptTemplate.from_template(PROMPT_TEMPLATE)
        prompt = prompt_template.format(context=context_text, question=query_text)

        # Scegli il LLM appropriato
        if force_openai:
            model = get_openai_llm()
            print("🤖 Forzato utilizzo OpenAI GPT-4")
        elif force_groq:
            model = get_groq_llm()
            print("⚡ Forzato utilizzo Groq")
        else:
            model = get_appropriate_llm(query_text)

        response = model.invoke(prompt)
        response_text = getattr(response, "content", response)

        sources = [doc.metadata.get("id", None) for doc in results]
        formatted_response = f"Risposta: {response_text}\nFonti: {sources}"
        print(formatted_response)
        return response_text

    except Exception as e:
        print(f"❌ Errore durante la query: {e}")
        print("💡 Controlla le variabili in .env (OPENAI_API_KEY, SUPABASE_URL, SUPABASE_KEY) e di aver caricato i PDF con populate_database.py")
        raise


if __name__ == "__main__":
    main()
