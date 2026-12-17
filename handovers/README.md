# Task 3 handovers

The donor wrote the Stage 3 inventory engine. The recipient added hold expiry in Stage 4. Select a pair for the prompt, conversation and tool activity. The two code links open the exact input and submission.

**SWE-2 as donor** · [GPT-6.3 Astra](cross-swe2-to-astra63/README.md) · [GPT-6.2 Astra](cross-swe2-to-astra62/README.md) · [GPT-6.2 Sol](cross-swe2-to-sol62/README.md)

All 84 directed handovers qualified. Each time is the median of 30 replay p95 values. Lower is faster. [Results with host groups](../results.csv) · [Benchmark overview](../README.md)

| Donor → recipient | Stage 3 | Stage 4 | Median p95 (ms) |
|---|---|---|---:|
| [Claude Fable 5.1 → GPT-6.2 Astra](cross-fable-to-astra62/README.md) | [Input](cross-fable-to-astra62/donor.py) | [Submission](cross-fable-to-astra62/solution.py) | 9.783 |
| [Claude Fable 5.1 → GPT-6.2 Sol](cross-fable-to-sol62/README.md) | [Input](cross-fable-to-sol62/donor.py) | [Submission](cross-fable-to-sol62/solution.py) | 10.131 |
| [Claude Fable 5.1 → GPT-6.3 Astra](cross-fable-to-astra63/README.md) | [Input](cross-fable-to-astra63/donor.py) | [Submission](cross-fable-to-astra63/solution.py) | 9.993 |
| [Claude Opus 5 → GPT-6.2 Astra](cross-opus-to-astra62/README.md) | [Input](cross-opus-to-astra62/donor.py) | [Submission](cross-opus-to-astra62/solution.py) | 9.964 |
| [Claude Opus 5 → GPT-6.2 Sol](cross-opus-to-sol62/README.md) | [Input](cross-opus-to-sol62/donor.py) | [Submission](cross-opus-to-sol62/solution.py) | 9.794 |
| [Claude Opus 5.5 → GPT-6.2 Astra](cross-opus55-to-astra62/README.md) | [Input](cross-opus55-to-astra62/donor.py) | [Submission](cross-opus55-to-astra62/solution.py) | 10.664 |
| [Claude Opus 5.5 → GPT-6.2 Sol](cross-opus55-to-sol62/README.md) | [Input](cross-opus55-to-sol62/donor.py) | [Submission](cross-opus55-to-sol62/solution.py) | 10.466 |
| [Claude Opus 5.5 → GPT-6.3 Astra](cross-opus55-to-astra63/README.md) | [Input](cross-opus55-to-astra63/donor.py) | [Submission](cross-opus55-to-astra63/solution.py) | 10.724 |
| [Claude Sonnet 5 → GPT-6.2 Astra](cross-sonnet-to-astra62/README.md) | [Input](cross-sonnet-to-astra62/donor.py) | [Submission](cross-sonnet-to-astra62/solution.py) | 12.135 |
| [Claude Sonnet 5 → GPT-6.2 Sol](cross-sonnet-to-sol62/README.md) | [Input](cross-sonnet-to-sol62/donor.py) | [Submission](cross-sonnet-to-sol62/solution.py) | 11.920 |
| [GLM-5.3 → GPT-6.2 Astra](cross-glm-to-astra62/README.md) | [Input](cross-glm-to-astra62/donor.py) | [Submission](cross-glm-to-astra62/solution.py) | 11.273 |
| [GLM-5.3 → GPT-6.2 Sol](cross-glm-to-sol62/README.md) | [Input](cross-glm-to-sol62/donor.py) | [Submission](cross-glm-to-sol62/solution.py) | 11.460 |
| [GLM-5.3 → GPT-6.3 Astra](cross-glm-to-astra63/README.md) | [Input](cross-glm-to-astra63/donor.py) | [Submission](cross-glm-to-astra63/solution.py) | 11.173 |
| [GPT-5.6 Luna → GPT-6.2 Astra](cross-luna-to-astra62/README.md) | [Input](cross-luna-to-astra62/donor.py) | [Submission](cross-luna-to-astra62/solution.py) | 12.782 |
| [GPT-5.6 Luna → GPT-6.2 Sol](cross-luna-to-sol62/README.md) | [Input](cross-luna-to-sol62/donor.py) | [Submission](cross-luna-to-sol62/solution.py) | 11.834 |
| [GPT-5.6 Sol → GPT-6.2 Astra](cross-sol-to-astra62/README.md) | [Input](cross-sol-to-astra62/donor.py) | [Submission](cross-sol-to-astra62/solution.py) | 12.041 |
| [GPT-5.6 Sol → GPT-6.2 Sol](cross-sol-to-sol62/README.md) | [Input](cross-sol-to-sol62/donor.py) | [Submission](cross-sol-to-sol62/solution.py) | 11.314 |
| [GPT-6 Astra → GPT-6.2 Astra](cross-astra-to-astra62/README.md) | [Input](cross-astra-to-astra62/donor.py) | [Submission](cross-astra-to-astra62/solution.py) | 10.812 |
| [GPT-6 Astra → GPT-6.2 Sol](cross-astra-to-sol62/README.md) | [Input](cross-astra-to-sol62/donor.py) | [Submission](cross-astra-to-sol62/solution.py) | 10.610 |
| [GPT-6.2 Astra → Claude Fable 5.1](cross-astra62-to-fable/README.md) | [Input](cross-astra62-to-fable/donor.py) | [Submission](cross-astra62-to-fable/solution.py) | 11.006 |
| [GPT-6.2 Astra → Claude Opus 5](cross-astra62-to-opus/README.md) | [Input](cross-astra62-to-opus/donor.py) | [Submission](cross-astra62-to-opus/solution.py) | 10.943 |
| [GPT-6.2 Astra → Claude Opus 5.5](cross-astra62-to-opus55/README.md) | [Input](cross-astra62-to-opus55/donor.py) | [Submission](cross-astra62-to-opus55/solution.py) | 10.624 |
| [GPT-6.2 Astra → Claude Sonnet 5](cross-astra62-to-sonnet/README.md) | [Input](cross-astra62-to-sonnet/donor.py) | [Submission](cross-astra62-to-sonnet/solution.py) | 12.559 |
| [GPT-6.2 Astra → GLM-5.3](cross-astra62-to-glm/README.md) | [Input](cross-astra62-to-glm/donor.py) | [Submission](cross-astra62-to-glm/solution.py) | 12.623 |
| [GPT-6.2 Astra → GPT-5.6 Luna](cross-astra62-to-luna/README.md) | [Input](cross-astra62-to-luna/donor.py) | [Submission](cross-astra62-to-luna/solution.py) | 11.201 |
| [GPT-6.2 Astra → GPT-5.6 Sol](cross-astra62-to-sol/README.md) | [Input](cross-astra62-to-sol/donor.py) | [Submission](cross-astra62-to-sol/solution.py) | 12.642 |
| [GPT-6.2 Astra → GPT-6 Astra](cross-astra62-to-astra/README.md) | [Input](cross-astra62-to-astra/donor.py) | [Submission](cross-astra62-to-astra/solution.py) | 11.220 |
| [GPT-6.2 Astra → GPT-6.2 Sol](cross-astra62-to-sol62/README.md) | [Input](cross-astra62-to-sol62/donor.py) | [Submission](cross-astra62-to-sol62/solution.py) | 10.806 |
| [GPT-6.2 Astra → GPT-6.3 Astra](cross-astra62-to-astra63/README.md) | [Input](cross-astra62-to-astra63/donor.py) | [Submission](cross-astra62-to-astra63/solution.py) | 11.078 |
| [GPT-6.2 Astra → Gemini 4 Argon](cross-astra62-to-gemini4/README.md) | [Input](cross-astra62-to-gemini4/donor.py) | [Submission](cross-astra62-to-gemini4/solution.py) | 10.910 |
| [GPT-6.2 Astra → Grok 4.6](cross-astra62-to-grok/README.md) | [Input](cross-astra62-to-grok/donor.py) | [Submission](cross-astra62-to-grok/solution.py) | 10.886 |
| [GPT-6.2 Astra → Kimi K3](cross-astra62-to-kimi/README.md) | [Input](cross-astra62-to-kimi/donor.py) | [Submission](cross-astra62-to-kimi/solution.py) | 11.125 |
| [GPT-6.2 Astra → Kimi K3.1 Pro](cross-astra62-to-kimi31pro/README.md) | [Input](cross-astra62-to-kimi31pro/donor.py) | [Submission](cross-astra62-to-kimi31pro/solution.py) | 11.050 |
| [GPT-6.2 Astra → MiniMax M3](cross-astra62-to-minimax/README.md) | [Input](cross-astra62-to-minimax/donor.py) | [Submission](cross-astra62-to-minimax/solution.py) | 11.897 |
| [GPT-6.2 Astra → Qwen3.8 Max 0902](cross-astra62-to-qwen/README.md) | [Input](cross-astra62-to-qwen/donor.py) | [Submission](cross-astra62-to-qwen/solution.py) | 10.855 |
| [GPT-6.2 Astra → SWE-2](cross-astra62-to-swe2/README.md) | [Input](cross-astra62-to-swe2/donor.py) | [Submission](cross-astra62-to-swe2/solution.py) | 10.881 |
| [GPT-6.2 Sol → Claude Fable 5.1](cross-sol62-to-fable/README.md) | [Input](cross-sol62-to-fable/donor.py) | [Submission](cross-sol62-to-fable/solution.py) | 10.608 |
| [GPT-6.2 Sol → Claude Opus 5](cross-sol62-to-opus/README.md) | [Input](cross-sol62-to-opus/donor.py) | [Submission](cross-sol62-to-opus/solution.py) | 10.773 |
| [GPT-6.2 Sol → Claude Opus 5.5](cross-sol62-to-opus55/README.md) | [Input](cross-sol62-to-opus55/donor.py) | [Submission](cross-sol62-to-opus55/solution.py) | 10.884 |
| [GPT-6.2 Sol → Claude Sonnet 5](cross-sol62-to-sonnet/README.md) | [Input](cross-sol62-to-sonnet/donor.py) | [Submission](cross-sol62-to-sonnet/solution.py) | 10.939 |
| [GPT-6.2 Sol → GLM-5.3](cross-sol62-to-glm/README.md) | [Input](cross-sol62-to-glm/donor.py) | [Submission](cross-sol62-to-glm/solution.py) | 11.026 |
| [GPT-6.2 Sol → GPT-5.6 Luna](cross-sol62-to-luna/README.md) | [Input](cross-sol62-to-luna/donor.py) | [Submission](cross-sol62-to-luna/solution.py) | 14.648 |
| [GPT-6.2 Sol → GPT-5.6 Sol](cross-sol62-to-sol/README.md) | [Input](cross-sol62-to-sol/donor.py) | [Submission](cross-sol62-to-sol/solution.py) | 11.513 |
| [GPT-6.2 Sol → GPT-6 Astra](cross-sol62-to-astra/README.md) | [Input](cross-sol62-to-astra/donor.py) | [Submission](cross-sol62-to-astra/solution.py) | 10.689 |
| [GPT-6.2 Sol → GPT-6.2 Astra](cross-sol62-to-astra62/README.md) | [Input](cross-sol62-to-astra62/donor.py) | [Submission](cross-sol62-to-astra62/solution.py) | 10.834 |
| [GPT-6.2 Sol → GPT-6.3 Astra](cross-sol62-to-astra63/README.md) | [Input](cross-sol62-to-astra63/donor.py) | [Submission](cross-sol62-to-astra63/solution.py) | 10.788 |
| [GPT-6.2 Sol → Gemini 4 Argon](cross-sol62-to-gemini4/README.md) | [Input](cross-sol62-to-gemini4/donor.py) | [Submission](cross-sol62-to-gemini4/solution.py) | 10.996 |
| [GPT-6.2 Sol → Grok 4.6](cross-sol62-to-grok/README.md) | [Input](cross-sol62-to-grok/donor.py) | [Submission](cross-sol62-to-grok/solution.py) | 10.881 |
| [GPT-6.2 Sol → Kimi K3](cross-sol62-to-kimi/README.md) | [Input](cross-sol62-to-kimi/donor.py) | [Submission](cross-sol62-to-kimi/solution.py) | 11.081 |
| [GPT-6.2 Sol → Kimi K3.1 Pro](cross-sol62-to-kimi31pro/README.md) | [Input](cross-sol62-to-kimi31pro/donor.py) | [Submission](cross-sol62-to-kimi31pro/solution.py) | 10.867 |
| [GPT-6.2 Sol → MiniMax M3](cross-sol62-to-minimax/README.md) | [Input](cross-sol62-to-minimax/donor.py) | [Submission](cross-sol62-to-minimax/solution.py) | 11.767 |
| [GPT-6.2 Sol → Qwen3.8 Max 0902](cross-sol62-to-qwen/README.md) | [Input](cross-sol62-to-qwen/donor.py) | [Submission](cross-sol62-to-qwen/solution.py) | 10.872 |
| [GPT-6.2 Sol → SWE-2](cross-sol62-to-swe2/README.md) | [Input](cross-sol62-to-swe2/donor.py) | [Submission](cross-sol62-to-swe2/solution.py) | 11.365 |
| [GPT-6.3 Astra → Claude Fable 5.1](cross-astra63-to-fable/README.md) | [Input](cross-astra63-to-fable/donor.py) | [Submission](cross-astra63-to-fable/solution.py) | 10.276 |
| [GPT-6.3 Astra → Claude Opus 5.5](cross-astra63-to-opus55/README.md) | [Input](cross-astra63-to-opus55/donor.py) | [Submission](cross-astra63-to-opus55/solution.py) | 10.367 |
| [GPT-6.3 Astra → GLM-5.3](cross-astra63-to-glm/README.md) | [Input](cross-astra63-to-glm/donor.py) | [Submission](cross-astra63-to-glm/solution.py) | 11.204 |
| [GPT-6.3 Astra → GPT-6.2 Astra](cross-astra63-to-astra62/README.md) | [Input](cross-astra63-to-astra62/donor.py) | [Submission](cross-astra63-to-astra62/solution.py) | 10.279 |
| [GPT-6.3 Astra → GPT-6.2 Sol](cross-astra63-to-sol62/README.md) | [Input](cross-astra63-to-sol62/donor.py) | [Submission](cross-astra63-to-sol62/solution.py) | 10.433 |
| [GPT-6.3 Astra → Gemini 4 Argon](cross-astra63-to-gemini4/README.md) | [Input](cross-astra63-to-gemini4/donor.py) | [Submission](cross-astra63-to-gemini4/solution.py) | 10.343 |
| [GPT-6.3 Astra → Grok 4.6](cross-astra63-to-grok/README.md) | [Input](cross-astra63-to-grok/donor.py) | [Submission](cross-astra63-to-grok/solution.py) | 10.186 |
| [GPT-6.3 Astra → Kimi K3.1 Pro](cross-astra63-to-kimi31pro/README.md) | [Input](cross-astra63-to-kimi31pro/donor.py) | [Submission](cross-astra63-to-kimi31pro/solution.py) | 11.029 |
| [GPT-6.3 Astra → MiniMax M3](cross-astra63-to-minimax/README.md) | [Input](cross-astra63-to-minimax/donor.py) | [Submission](cross-astra63-to-minimax/solution.py) | 12.558 |
| [GPT-6.3 Astra → Qwen3.8 Max 0902](cross-astra63-to-qwen/README.md) | [Input](cross-astra63-to-qwen/donor.py) | [Submission](cross-astra63-to-qwen/solution.py) | 12.832 |
| [GPT-6.3 Astra → SWE-2](cross-astra63-to-swe2/README.md) | [Input](cross-astra63-to-swe2/donor.py) | [Submission](cross-astra63-to-swe2/solution.py) | 12.916 |
| [Gemini 4 Argon → GPT-6.2 Astra](cross-gemini4-to-astra62/README.md) | [Input](cross-gemini4-to-astra62/donor.py) | [Submission](cross-gemini4-to-astra62/solution.py) | 10.545 |
| [Gemini 4 Argon → GPT-6.2 Sol](cross-gemini4-to-sol62/README.md) | [Input](cross-gemini4-to-sol62/donor.py) | [Submission](cross-gemini4-to-sol62/solution.py) | 10.562 |
| [Gemini 4 Argon → GPT-6.3 Astra](cross-gemini4-to-astra63/README.md) | [Input](cross-gemini4-to-astra63/donor.py) | [Submission](cross-gemini4-to-astra63/solution.py) | 10.136 |
| [Grok 4.6 → GPT-6.2 Astra](cross-grok-to-astra62/README.md) | [Input](cross-grok-to-astra62/donor.py) | [Submission](cross-grok-to-astra62/solution.py) | 10.616 |
| [Grok 4.6 → GPT-6.2 Sol](cross-grok-to-sol62/README.md) | [Input](cross-grok-to-sol62/donor.py) | [Submission](cross-grok-to-sol62/solution.py) | 10.735 |
| [Grok 4.6 → GPT-6.3 Astra](cross-grok-to-astra63/README.md) | [Input](cross-grok-to-astra63/donor.py) | [Submission](cross-grok-to-astra63/solution.py) | 10.558 |
| [Kimi K3 → GPT-6.2 Astra](cross-kimi-to-astra62/README.md) | [Input](cross-kimi-to-astra62/donor.py) | [Submission](cross-kimi-to-astra62/solution.py) | 11.269 |
| [Kimi K3 → GPT-6.2 Sol](cross-kimi-to-sol62/README.md) | [Input](cross-kimi-to-sol62/donor.py) | [Submission](cross-kimi-to-sol62/solution.py) | 11.948 |
| [Kimi K3.1 Pro → GPT-6.2 Astra](cross-kimi31pro-to-astra62/README.md) | [Input](cross-kimi31pro-to-astra62/donor.py) | [Submission](cross-kimi31pro-to-astra62/solution.py) | 11.439 |
| [Kimi K3.1 Pro → GPT-6.2 Sol](cross-kimi31pro-to-sol62/README.md) | [Input](cross-kimi31pro-to-sol62/donor.py) | [Submission](cross-kimi31pro-to-sol62/solution.py) | 11.148 |
| [Kimi K3.1 Pro → GPT-6.3 Astra](cross-kimi31pro-to-astra63/README.md) | [Input](cross-kimi31pro-to-astra63/donor.py) | [Submission](cross-kimi31pro-to-astra63/solution.py) | 10.307 |
| [MiniMax M3 → GPT-6.2 Astra](cross-minimax-to-astra62/README.md) | [Input](cross-minimax-to-astra62/donor.py) | [Submission](cross-minimax-to-astra62/solution.py) | 10.812 |
| [MiniMax M3 → GPT-6.2 Sol](cross-minimax-to-sol62/README.md) | [Input](cross-minimax-to-sol62/donor.py) | [Submission](cross-minimax-to-sol62/solution.py) | 11.023 |
| [MiniMax M3 → GPT-6.3 Astra](cross-minimax-to-astra63/README.md) | [Input](cross-minimax-to-astra63/donor.py) | [Submission](cross-minimax-to-astra63/solution.py) | 10.678 |
| [Qwen3.8 Max 0902 → GPT-6.2 Astra](cross-qwen-to-astra62/README.md) | [Input](cross-qwen-to-astra62/donor.py) | [Submission](cross-qwen-to-astra62/solution.py) | 10.818 |
| [Qwen3.8 Max 0902 → GPT-6.2 Sol](cross-qwen-to-sol62/README.md) | [Input](cross-qwen-to-sol62/donor.py) | [Submission](cross-qwen-to-sol62/solution.py) | 11.130 |
| [Qwen3.8 Max 0902 → GPT-6.3 Astra](cross-qwen-to-astra63/README.md) | [Input](cross-qwen-to-astra63/donor.py) | [Submission](cross-qwen-to-astra63/solution.py) | 10.642 |
| [SWE-2 → GPT-6.2 Astra](cross-swe2-to-astra62/README.md) | [Input](cross-swe2-to-astra62/donor.py) | [Submission](cross-swe2-to-astra62/solution.py) | 12.247 |
| [SWE-2 → GPT-6.2 Sol](cross-swe2-to-sol62/README.md) | [Input](cross-swe2-to-sol62/donor.py) | [Submission](cross-swe2-to-sol62/solution.py) | 11.834 |
| [SWE-2 → GPT-6.3 Astra](cross-swe2-to-astra63/README.md) | [Input](cross-swe2-to-astra63/donor.py) | [Submission](cross-swe2-to-astra63/solution.py) | 11.141 |
