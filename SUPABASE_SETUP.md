# Supabase Setup for RAG Agent

This guide explains how to configure Supabase as a vector database for the RAG agent.

## Prerequisites

1. Supabase account at https://supabase.com
2. Created Supabase project

## Configuration Steps

### 1. Create a Supabase Project
- Access the Supabase dashboard
- Click on "New Project"
- Enter name, password, and region
- Click "Create new project"

### 2. Enable the vector extension
- In the dashboard, go to Database > Extensions
- Search for "vector" and enable the extension
- Restart the database (FROM THE SETTINGS)

### 3. Get credentials
- Go to Settings > API
- Copy Project URL and anon public key

### 4. Configure environment variables
- Copy the example file:
  ```bash
  cp env.example .env
  ```
- Insert credentials in the `.env` file:
  ```env
  SUPABASE_URL=https://your-project.supabase.co
  SUPABASE_KEY=eyJ...
  ```

### 5. Create the database table
- Execute:
  ```bash
  python setup_supabase.py
  ```
- The `documents` table with vector index will be created

## Verify configuration
- Execute:
  ```bash
  python test_rag.py
  ```
- Expected output:
  - Supabase connection successful
  - Vector store configured
  - Number of documents: 0

## Troubleshooting

- Error "vector extension not enabled": enable the extension and restart the database
- Error "SUPABASE_URL not found": verify the `.env` file
- Error "permission denied": use the anon public key, check policies
- Error "connection timeout": verify connection and URL

## Monitoring

- View documents from Database > Tables
- Check logs from Database > Logs
- Monitor resources from Usage

## Recommended security policies

```sql
-- Public read access
CREATE POLICY "Allow public read access" ON documents
FOR SELECT USING (true);

-- Insert only for authenticated users (optional)
CREATE POLICY "Allow authenticated insert" ON documents
FOR INSERT WITH CHECK (auth.role() = 'authenticated');
```

## Costs

- Database: 500MB free
- Bandwidth: 2GB/month
- API calls: 50,000/month

For larger projects, consider the Pro plan.

## Support

- Documentation: https://supabase.com/docs
- Forum: https://github.com/supabase/supabase/discussions
- Supabase support for specific issues 