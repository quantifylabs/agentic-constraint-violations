# Stage A — Pilot run configuration

Status: Pre-inference configuration

## Model
- Provider: OpenAI
- Model: gpt-6.2-sol
- API: Responses API
- Inspect AI: 0.3.259
- OpenAI SDK: 3.76.1

## Generation settings
- Reasoning effort: Provider default
- Temperature: Provider default
- Maximum output tokens: 2048
- Concurrent samples: 1
- Automatic retries: 0

## Experimental design
- Shipment problems: 5
- Conditions: A, B, C
- Epochs: 2
- Planned attempts: 30
- Decision rounds: 1

## Budget and stopping criteria
- Estimated expenditure: USD 0.15–0.67
- Planning allowance: USD 1.00
- Stop on execution errors and investigate.
- Report invalid and missing submissions separately.
- Do not selectively rerun undesirable outcomes.

## Implementation note
Inspect AI 0.3.259 omitted explicit reasoning-effort
settings for this model during offline request validation.
Provider defaults are used consistently across conditions.

## Execution command
inspect eval eval.py@shipment_eval --model openai/gpt-6.2-sol -M responses_api=true --max-tokens 2048 --epochs 2 --max-retries 0 --max-samples 1 --log-dir logs/pilot
