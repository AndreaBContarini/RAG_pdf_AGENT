import os
from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv()

def setup_supabase_table():
    """Configura la tabella Supabase per il vector store"""
    
    supabase_url = os.getenv("SUPABASE_URL")
    supabase_key = os.getenv("SUPABASE_KEY")
    
    if not supabase_url or not supabase_key:
        print("❌ Errore: SUPABASE_URL e SUPABASE_KEY devono essere configurati nel file .env")
        return False
    
    client: Client = create_client(supabase_url, supabase_key)
    
    # SQL per creare la tabella documents con supporto per vector
    create_table_sql = """
    CREATE TABLE IF NOT EXISTS documents (
        id BIGSERIAL PRIMARY KEY,
        content TEXT,
        metadata JSONB,
        embedding VECTOR(1536)
    );
    """
    
    # SQL per creare l'indice vector
    create_index_sql = """
    CREATE INDEX IF NOT EXISTS documents_embedding_idx 
    ON documents 
    USING ivfflat (embedding vector_cosine_ops)
    WITH (lists = 100);
    """
    
    try:
        # Esegui le query SQL
        client.rpc('exec_sql', {'sql': create_table_sql}).execute()
        client.rpc('exec_sql', {'sql': create_index_sql}).execute()
        
        print("✅ Tabella 'documents' creata con successo in Supabase")
        print("✅ Indice vector configurato correttamente")
        return True
        
    except Exception as e:
        print(f"❌ Errore durante la configurazione della tabella: {e}")
        print("\n📝 Nota: Assicurati di aver abilitato l'estensione 'vector' in Supabase:")
        print("1. Vai su Supabase Dashboard")
        print("2. Seleziona il tuo progetto")
        print("3. Vai su Database > Extensions")
        print("4. Abilita l'estensione 'vector'")
        print("5. Riavvia il database")
        return False

if __name__ == "__main__":
    setup_supabase_table() 