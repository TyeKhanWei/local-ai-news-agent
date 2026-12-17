# Guide: teaching a small model topic labels (Phase 4)

A bigger model (the teacher, `gemma4:12b`) labels posts, and a small model (the student, `Qwen3.5-0.8B`) is fine-tuned with LoRA to copy it. Since 17 Dec 2026 the student labels the digest's topics. Run the long steps with the Mac plugged in and nothing else heavy running.

## 1. The teacher's labels

```bash
uv run scripts/label_with_teacher.py
```

Has the teacher give a topic to every post since 17 Nov 2026, the same way the digest labels topics. A hash of each post's web address puts it in training, validation or test for good (`core/split.py`), so the split never changes. Labels are saved at once, so the run can be stopped and started again. The first run labelled 622 posts in about 20 minutes. Do not run it around 8:00, when the digest needs the Mac.

## 2. The training data

```bash
uv run scripts/make_dataset.py
```

Turns each training post into a chat example: the digest's topic prompt as the question and the teacher's topic as the answer. 440 go to `data/finetune/train.jsonl` and 55 to `valid.jsonl`, which training only checks against. Test posts are left out.

## 3. Training

```bash
uv run scripts/train_student.py
```

Fine-tunes the student with LoRA through `mlx-lm` on the Mac's GPU. LoRA trains a small set of extra weights (3.6 million, under 0.5% of the model) instead of all of it. The original weights come from Hugging Face (`Qwen/Qwen3.5-0.8B`, 1.75 GB, downloaded once into `~/.cache/huggingface`). Adapters are saved in `data/finetune/adapters`, with a checkpoint every 50 steps.

- **Settings** in `src/ai_workspace/core/config.py`: `LORA_STEPS` (660, three passes over the data), `LORA_LEARNING_RATE` (3e-5) and `LORA_BATCH_SIZE` (2; batch 4 runs out of memory).
- **Time:** about 47–53 minutes. Stop other models first.
- **A quick check:** `train_student.py 10` trains 10 steps, to see that everything works in a few minutes.

## 4. Into Ollama

```bash
uv run scripts/export_student.py
```

Adds the trained adapters into a copy of the original weights (`data/finetune/<name>/`, 1.6 GB) and imports it into Ollama under the name in `TUNED_STUDENT_MODEL`, at 8-bit (1.3 GB). It takes a few seconds. From then on it is an ordinary Ollama model.

## 5. The score

```bash
uv run scripts/score_student.py
uv run scripts/score_student.py qwen3.5:9b
```

Has a model label the posts and counts how often it agrees with the teacher on the test posts, saving the result in `evals/results/`. With no name it scores the fine-tuned student. Labelling about 900 posts takes under two minutes.

## Numbers so far

| Model | Test posts (127) | All 234 unseen posts |
|---|---|---|
| Always "business" | 49% | — |
| Student before training | 31% | — |
| Run 1 (1e-5, one pass) | 83% | 74% |
| Run 2 (1e-4, three passes) | 47% | 44% (collapsed) |
| **Run 3 (3e-5, three passes)** | **88%** | **85%** (198) |
| `qwen3.5:9b` | 87% | 85% (199) |

Run 3 labels a post in 0.04 s with 3.4 GB loaded, against 0.86 s and 12.5 GB for the 9b, so `TOPIC_MODEL` is now `qwen3.5-0.8b-topics3`. It matches all 440 of its training posts, so score it again on new posts from 2027-01-20 to check it did not only memorize.

## Read more

- [The fine-tuning write-up](../write-ups/fine-tuning.md): what each run taught.
- [decisions.md](../decisions.md), section "Fine-tuning".
