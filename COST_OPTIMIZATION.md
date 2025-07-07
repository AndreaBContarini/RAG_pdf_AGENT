# Cost Optimization - LLM Routing

## Strategy

The RAG agent uses a routing system to reduce costs:
- Groq for simple queries (fast, economical)
- OpenAI GPT-4 for complex queries (more expensive, higher quality)

## Cost Comparison

- OpenAI GPT-4: approximately $0.03/1K input tokens, $0.06/1K output tokens
- Groq: approximately $0.0001/1K input tokens, $0.0002/1K output tokens

## Automatic Routing

- Simple queries (Groq): less than 50 characters, single question, keywords like "what", "who", "when", "where", "how much", "which".
- Complex queries (OpenAI): articulated requests, explanations, comparisons, multiple questions.

Examples:
- Groq: "How much money does each player receive?"
- OpenAI: "Explain all Monopoly rules in detail"

## Force Provider

- Force OpenAI:
  ```bash
  python query_data.py --force-openai "Question"
  ```
- Force Groq:
  ```bash
  python query_data.py --force-groq "Question"
  ```

## Cost Monitoring

- View logs:
  ```bash
  tail -f logs/rag_agent_*.log | grep -E "(OpenAI|Groq)"
  ```
- Count queries per provider:
  ```bash
  grep -c "OpenAI" logs/rag_agent_*.log
  grep -c "Groq" logs/rag_agent_*.log
  ```

## Suggestions

- Configure Groq in the `.env` file to maximize savings
- Use specific and concise queries when possible
- Regularly monitor logs to optimize provider usage

## Advanced Configuration

- Modify routing criteria in `query_data.py` (function `is_simple_query`)
- Change LLM model in the `.env` file (e.g., `OPENAI_MODEL=gpt-4-turbo`, `GROQ_MODEL=mixtral-8x7b-32768`)

## Savings Example

Scenario: 100 queries/day
- OpenAI only: $15-30/day
- Intelligent routing: 70 Groq queries ($0.02), 30 OpenAI queries ($5-10) → 60-80% savings

## Groq Limits (Llama 3 8B)
- 30 requests/minute (RPM)
- 14,400 requests/day (RPD)
- 14,400 tokens/minute (TPM)

Exceeding these limits results in temporary errors.

## Best Practices

1. Always configure Groq to save money
2. Monitor logs
3. Test Groq response quality
4. Optimize queries
5. Use manual flags if necessary

## Support

- Check logs for the provider used
- Verify API key configuration
- Test with `--force-openai` and `--force-groq` flags 