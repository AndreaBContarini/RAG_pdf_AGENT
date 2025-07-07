import os
from dotenv import load_dotenv
from supabase import create_client, Client
from langchain_community.vectorstores.supabase import SupabaseVectorStore
from langchain.schema.document import Document

load_dotenv()

class SupabaseConfig:
    def __init__(self):
        self.supabase_url = os.getenv("SUPABASE_URL")
        self.supabase_key = os.getenv("SUPABASE_KEY")
        
        if not self.supabase_url or not self.supabase_key:
            raise ValueError("SUPABASE_URL e SUPABASE_KEY devono essere configurati nel file .env")
        
        self.client: Client = create_client(self.supabase_url, self.supabase_key)
    
    def get_vector_store(self, embedding_function, table_name="documents"):
        """Crea un'istanza del vector store di Supabase"""
        return SupabaseVectorStore(
            client=self.client,
            embedding=embedding_function,
            table_name=table_name
        )
    
    def clear_documents(self, table_name="documents"):
        """Cancella tutti i documenti dalla tabella specificata"""
        try:
            self.client.table(table_name).delete().neq("id", 0).execute()
            print(f"✅ Database cancellato dalla tabella {table_name}")
        except Exception as e:
            print(f"❌ Errore durante la cancellazione del database: {e}")
    
    def get_document_count(self, table_name="documents"):
        """Ottiene il numero di documenti nella tabella"""
        try:
            response = self.client.table(table_name).select("id").execute()
            return len(response.data)
        except Exception as e:
            print(f"❌ Errore durante il conteggio dei documenti: {e}")
            return 0 