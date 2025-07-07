import argparse
import os
from langchain_community.document_loaders import PyPDFDirectoryLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain.schema.document import Document
from get_embedding_function import get_embedding_function
from supabase_config import SupabaseConfig

# Costanti di configurazione
DATA_PATH = "data"
CHUNK_SIZE = 800
CHUNK_OVERLAP = 80
SUPABASE_TABLE_NAME = "documents"

# Funzioni di utilità PDF

def list_pdfs():
    print("PDF trovati nella cartella data/:")
    for file in os.listdir(DATA_PATH):
        if file.lower().endswith(".pdf"):
            print(f" - {file}")

def validate_pdfs():
    valid_files = []
    invalid_files = []
    for file in os.listdir(DATA_PATH):
        if file.lower().endswith(".pdf"):
            path = os.path.join(DATA_PATH, file)
            try:
                with open(path, "rb") as f:
                    header = f.read(4)
                    if header == b"%PDF":
                        valid_files.append(path)
                    else:
                        invalid_files.append(path)
            except Exception:
                invalid_files.append(path)
    return valid_files, invalid_files

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true", help="Reset del database.")
    args = parser.parse_args()

    valid_files, invalid_files = validate_pdfs()
    if not valid_files:
        print("Nessun PDF valido trovato nella cartella data/")
        list_pdfs()
        return
    if invalid_files:
        print("Alcuni PDF non sono validi:")
        for file in invalid_files:
            print(f"   - {os.path.basename(file)}")
    print(f"{len(valid_files)} PDF validi trovati")

    supabase_config = SupabaseConfig()
    if args.reset:
        print("Cancellazione Database")
        supabase_config.clear_documents()

    documents = load_documents()
    chunks = split_documents(documents)
    add_to_supabase(chunks, supabase_config)

def load_documents():
    loader = PyPDFDirectoryLoader(DATA_PATH)
    return loader.load()

def split_documents(documents: list[Document]):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        length_function=len,
        is_separator_regex=False,
    )
    return splitter.split_documents(documents)

def add_to_supabase(chunks: list[Document], supabase_config: SupabaseConfig):
    embedding_function = get_embedding_function()
    vector_store = supabase_config.get_vector_store(embedding_function)
    chunks_with_ids = calculate_chunk_ids(chunks)
    existing_count = supabase_config.get_document_count()
    print(f"Numero di documenti esistenti nel DB: {existing_count}")
    if chunks_with_ids:
        print(f"Aggiunta di nuovi documenti: {len(chunks_with_ids)}")
        try:
            vector_store.add_documents(chunks_with_ids)
            print("Documenti aggiunti con successo a Supabase")
        except Exception as e:
            print(f"Errore durante l'aggiunta dei documenti: {e}")
    else:
        print("Nessun nuovo documento da aggiungere")

def calculate_chunk_ids(chunks):
    last_page_id = None
    current_chunk_index = 0
    for chunk in chunks:
        source = chunk.metadata.get("source")
        page = chunk.metadata.get("page")
        current_page_id = f"{source}:{page}"
        if current_page_id == last_page_id:
            current_chunk_index += 1
        else:
            current_chunk_index = 0
        chunk_id = f"{current_page_id}:{current_chunk_index}"
        last_page_id = current_page_id
        chunk.metadata["id"] = chunk_id
    return chunks

if __name__ == "__main__":
    main()
