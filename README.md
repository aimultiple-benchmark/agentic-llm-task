# AIM-Code Bench · Inventory reservations

**[Download Task 3 data and code (ZIP)](https://github.com/aimultiple-benchmark/agentic-llm-task/releases/download/task3-v3/inventory-task3-v3.zip)** · [Release notes](https://github.com/aimultiple-benchmark/agentic-llm-task/releases/tag/task3-v3)

How well can a coding agent change an inventory engine without breaking earlier behavior? We tested 18 models on four successive requirements. We also asked agents to finish another model’s code.

**[Read SWE-2’s complete session](examples/swe-2/README.md)** · **[Browse all 84 handovers](handovers/README.md)** · **[Browse all 156 results](results.csv)** · [See the four-task benchmark](https://aimultiple.com/agentic-llm)

The walkthrough follows four prompts in a single Devin CLI session. Expand any of the 38 tool calls to see exactly what the agent read, wrote, changed or ran and what it got back. Each stage links to that version of the code and tests.

## Handover examples

Compare the same SWE-2 project continued by [GPT-6.3 Astra](handovers/cross-swe2-to-astra63/README.md) and [GPT-6.2 Astra](handovers/cross-swe2-to-astra62/README.md). Each page shows the code diff, prompt, replies and tool outputs. The [handover index](handovers/README.md) lists all 84 pairs with the donor first.

## Inside the download

Choose a `program_id` in `results.csv` and open its folder in `programs/`. Start with `conversation.md` for the prompt and replies. Match the step numbers to `trajectory.jsonl` for tool inputs and outputs. The same folder contains the submitted code, tests and 30 replay records. For handovers, `donor/` shows the starting project.

The ZIP includes benchmark workloads, recorded responses, reference code and file checksums. The `history/` folders keep additional attempts and evaluations separate from the 156 results in version 3.

## The four stages

| Stage | What changes | SWE-2 implementation |
|---|---|---|
| [1. Stock holds](stages/1/TASK.md) | Reserve stock, confirm or cancel a hold, and report availability. | [solution.py](examples/swe-2/stage-1/solution.py) |
| [2. Atomic baskets](stages/2/TASK.md) | Reserve every item in an order together. If any item is short, leave all stock unchanged. | [solution.py](examples/swe-2/stage-2/solution.py) |
| [3. Request retries](stages/3/TASK.md) | Return the original response to a repeated request. Detect conflicting uses of the same key. | [solution.py](examples/swe-2/stage-3/solution.py) |
| [4. Hold expiry](stages/4/TASK.md) | Release expired holds at the exact clock boundary. A retry must never revive a hold. | [solution.py](examples/swe-2/stage-4/solution.py) |

The [stage folders](stages) include each prompt, specification, sample inputs and development check. To run the Stage 2 example from the repository root, use Python 3.11 or later.

```sh
cd examples/swe-2/stage-2
python3 test_dev.py
python3 test_extra.py 60
```

These are development checks. Their timings differ from the benchmark measurements.

## Reading the results

| Group | Evaluated | Eligible |
|---|---:|---:|
| Models extending their own code | 72 | 71 |
| Models finishing another model’s code | 84 | 84 |
| Total | 156 | 155 |

Each program has 30 recorded replays, for 4,680 in this comparison. The latency column gives the median of the 30 replay p95 values, in milliseconds. Lower is faster. Programs must return the correct responses and final inventory state to qualify. Gemini 4 Argon returned invalid JSON in Stage 1. Its latency is blank.

In [results.csv](results.csv), `program_id` identifies the stage or directed handover. `model_key` is the model doing the work and `donor_model_key` identifies the previous author in a handover. A handover starts from the donor’s Stage 3 code and implements Stage 4. Host groups identify the original measurement environment. Timings are unadjusted across hosts.

This is Task 3 of the four-task benchmark, data version 3.

