# Teaching a small model topic labels (Phase 4)

*Written 16 Dec 2026.*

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
| `qwen3.5:9b` (today's labeller) | 87% | 85% (199) | 80% (350) |

The 234 unseen posts are the validation and test posts plus the 52 posts of the 9 Dec digest, which came in after the training data was made.

## What I learned

- **One good-looking number can flatter.** Run 1's 83% was on a test set that is half business posts, the student's favourite answer. On all 234 unseen posts it was 74%, eleven points behind the 9b. Score on more than one set before believing a number.
- **Under-learning shows on the training data itself.** Run 1 matched only 80% of the posts it was trained on, so it had not finished learning, and a second run went for three passes at a learning rate ten times higher.
- **Too high a learning rate breaks a small model.** Run 2 answered "business" for every post, in MLX and in Ollama alike. Its validation loss (about 0.25) did not warn of this, because the loss is averaged over easy tokens too. Only the real score did.
- **The fix is the next run, not a guess.** A third run, at 3e-5 between the two, is set up in `config.py` (`TUNED_STUDENT_MODEL = "qwen3.5-0.8b-topics3"`). It was started on 16 Dec and stopped at its first step, so it has no score yet.

## The decision

The digest can take its topic labels from any model with one setting, `TOPIC_MODEL`. It stays `qwen3.5:9b` for now: the best student is 74% against 85%, and a digest with wrong topics is worse than one that takes a few more seconds. The student takes over only if a run comes within a few points of the 9b on the 234 unseen posts.

## How to repeat it

```bash
uv run scripts/train_student.py
uv run scripts/export_student.py
uv run scripts/score_student.py qwen3.5-0.8b-topics3
```

Training takes about 53 minutes for three passes, so run it with the Mac plugged in. Scores are saved in `evals/results/`.
