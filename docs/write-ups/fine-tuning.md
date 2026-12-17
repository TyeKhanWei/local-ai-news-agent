# Teaching a small model topic labels (Phase 4)

*Written 16 Dec 2026, finished 17 Dec.*

## The question

Each morning the digest asks `qwen3.5:9b` for each post's topic (models, tools, research, business or engineering). Could a model ten times smaller, `Qwen3.5-0.8B`, learn to do the same job by copying a bigger teacher? A smaller model would load faster and leave more of the 16 GB free.

## How it was done

1. **The teacher.** `gemma4:12b` labelled 622 saved posts in about 20 minutes. A hash of each post's web address puts it in training (440), validation (55) or test (127) for good, so a post never moves between parts (`core/split.py`).
2. **Before.** Out of the box, the 0.8B student agreed with the teacher on 39 of the 127 test posts (31%), below the 49% of always saying "business". `qwen3.5:9b` agreed on 111 (87%).
3. **Fine-tuning with LoRA.** LoRA freezes the model and trains two thin matrices beside each weight matrix, so only about 0.4% of the numbers learn. It ran with `mlx-lm` on the Mac's GPU, at batch 2 with gradient checkpointing (batch 4 ran out of memory), and only the answer word was scored (`--mask-prompt`).
4. **Into Ollama.** `scripts/export_student.py` adds the trained matrices into the original weights (W + 20·BA) and imports the result with `ollama create`. MLX's own `fuse` command could not be used, because MLX renames and reshapes Qwen 3.5's weights.

## Results

All numbers are agreement with the teacher.

| Model | Test (127) | All 234 unseen posts | Its own 440 training posts |
|---|---|---|---|
| Always "business" | 49% | — | — |
| `qwen3.5:0.8b`, before | 31% | — | — |
| Run 1: 1 pass, learning rate 1e-5, 36 min | **83%** | **74%** (174) | 80% (354) |
| Run 2: 3 passes, learning rate 1e-4, 53 min | 47% | 44% (102) | 39% (173) |
| **Run 3: 3 passes, learning rate 3e-5, 47 min** | **88%** (112) | **85%** (198) | 100% (440) |
| `qwen3.5:9b` (the labeller until 17 Dec) | 87% (111) | 85% (199) | 80% (350) |

The 234 unseen posts are the validation and test posts plus the 52 posts of the 9 Dec digest, which came in after the training data was made.

## What I learned

- **One good-looking number can flatter.** Run 1's 83% was on a test set that is half business posts, the student's favourite answer. On all 234 unseen posts it was 74%, eleven points behind the 9b. Score on more than one set before believing a number.
- **Under-learning shows on the training data itself.** Run 1 matched only 80% of the posts it was trained on, so it had not finished learning, and a second run went for three passes at a learning rate ten times higher.
- **Too high a learning rate breaks a small model.** Run 2 answered "business" for every post, in MLX and in Ollama alike. Its validation loss (about 0.25) did not warn of this, because the loss is averaged over easy tokens too. Only the real score did.
- **The fix was in between.** Run 3 went back to three passes at 3e-5, between the rate that learned too little and the one that broke. It matched the 9b on unseen posts, one post behind (198 against 199 of 234).
- **Perfect on its training posts is a warning, not a win.** Run 3 matches all 440 of the posts it trained on, so part of what it learned may be those exact posts. That is why the unseen-post score decides, and why it should be scored again on new posts in a few weeks.

## The decision

The digest takes its topic labels from any model with one setting, `TOPIC_MODEL`. The bar, set before the third run, was that the student takes over only if it comes within a few points of the 9b on the 234 unseen posts. Run 3 came within one post, so since 17 Dec `TOPIC_MODEL` is `qwen3.5-0.8b-topics3`.

What it saves, measured on the same 40 posts:

| | Time per label | Memory loaded |
|---|---|---|
| `qwen3.5:9b` | 0.86 s | 12.5 GB |
| `qwen3.5-0.8b-topics3` | 0.04 s | 3.4 GB |

On its first real morning it labelled 28 new posts in 4 seconds, script start to finish. For one digest that saves under a minute, because the 9b still loads afterwards to write the summaries. The bigger lesson is the method: a 0.8B model, taught by a 12B one for under an hour on a laptop, does one narrow job as well as a 9B model.

## How to repeat it

```bash
uv run scripts/train_student.py
uv run scripts/export_student.py
uv run scripts/score_student.py qwen3.5-0.8b-topics3
```

Training takes 47–53 minutes for three passes, so run it with the Mac plugged in. Scores are saved in `evals/results/`.
