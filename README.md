# RAG AGENT FOR PDFs

A Retrieval-Augmented Generation (RAG) agent that uses Supabase as a vector database to efficiently and scalably query PDF documents.

## Key Features

- Supabase vector database for semantic search
- Automatic PDF processing from the `data/` folder
- Support for OpenAI, AWS Bedrock, and Ollama embeddings
- LLM: OpenAI GPT-4 for complex queries, Groq for simple queries (cost optimization)
- Automatic LLM provider routing based on query complexity
- Return of PDF document sources

## Prerequisites

1. Python 3.8+
2. Supabase account with vector extension enabled
3. OpenAI API Key (required for GPT-4)
4. Groq API Key (optional, for cost optimization)
5. AWS Account (optional, for Bedrock embeddings)

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd RAG_pdf_AGENT
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Configure environment variables:
Copy the example file and insert your keys:
```bash
cp env.example .env
```
Modify the `.env` file with your credentials.

4. Configure Supabase:
- Enable the "vector" extension from the Supabase dashboard
- Execute:
```bash
python setup_supabase.py
```

5. Configure LLM models:
- OpenAI: get an API Key and insert it in `.env`
- Groq: get an API Key and insert it in `.env` (optional)

## Usage

1. Populate the database with PDFs:
```bash
# Add PDFs to the data/ folder before executing
python populate_database.py
```
To reset the database:
```bash
python populate_database.py --reset
```

2. Query documents:
```bash
python query_data.py "Your question here"
```
Examples:
```bash
python query_data.py "How do you play Monopoly?"
python query_data.py "What are the rules of Ticket to Ride?"
```

## PDF Management and Updates

To add, remove, or update PDFs queryable by the system:

- **Add a new PDF:**
  1. Copy the PDF file to the `data/` folder.
  2. Execute:
     ```bash
     python populate_database.py
     ```
  The new file will be indexed and made available for queries.

- **Remove a PDF:**
  1. Delete the file from the `data/` folder.
  2. Execute:
     ```bash
     python populate_database.py --reset
     ```
  This command clears and rebuilds the database only with PDFs currently present in the folder.

- **Update a PDF (replacement):**
  1. Replace the file in the `data/` folder.
  2. Execute:
     ```bash
     python populate_database.py --reset
     ```
  This way the database will reflect exactly the files present in the folder.

**Note:** Every time you modify PDFs in the `data/` folder, always run the population script to update the database.

## Groq Limits (Llama 3 8B)

- 30 requests per minute (RPM)
- 14,400 requests per day (RPD)
- 14,400 tokens per minute (TPM)

Exceeding these limits results in temporary errors in responses.

## Advanced Configuration

- Modify the `get_embedding_function.py` file to change embedding providers
- Modify the `get_llm_function.py` file to change LLM providers

## Project Structure

RAG_pdf_AGENT/
├── data/                   # PDFs to process
├── get_embedding_function.py  # Embedding configuration
├── populate_database.py       # Database population
├── query_data.py             # Document queries
├── supabase_config.py        # Supabase configuration
├── setup_supabase.py         # Initial Supabase setup
├── requirements.txt          # Python dependencies
├── env.example               # Environment variables template
└── README.md                 # This file

## Troubleshooting

- Error "vector extension not enabled": enable the vector extension and restart the database
- Error "SUPABASE_URL not found": verify the `.env` file
- Error "OpenAI API key not found": verify the variable in the `.env` file
- Error "Groq API key not found": verify the variable in the `.env` file (optional)
- Error AWS Bedrock: verify AWS credentials

## Contributing

1. Fork the project
2. Create a branch for your feature
3. Commit your changes
4. Push the branch
5. Open a Pull Request

## License

This project is under MIT license. See the LICENSE file for details.
