# Sampling Lab

A short offline lesson on why samples can match even when the underlying cosine differs. Start with the time grid, predict from points alone, overlay two candidates, and vary only the sample rate. Then distinguish two explanations of a shared wrong answer and try one independent transfer problem.

[中文快速开始](QUICKSTART.zh-CN.md) · [Release notes](RELEASE_NOTES.md) · [Boundaries](BOUNDARIES.md) · [MIT License](LICENSE)

## Start without installing anything

Extract the reviewed archive and open `lab/index.html` in a browser. It needs no server, account, external font, package, or network access. The graph and question buttons work with a keyboard. Textual sample readings remain available, and the no-script path includes a table and a paper exercise. Answers on the browser pages do not leave the browser or persist after closing or refreshing.

The adjacent `lab/transfer.html` is a separate, answer-after-attempt exercise. The adjacent `lab/rehearse-delay.html` uses a different item and does **not** measure elapsed time or issue a formal retention score. The GUI is separate from the optional terminal practice log; one does not write progress to the other.

## Exact scope and reproducibility

The graph shows real, zero-phase unit cosines, uniformly sampled without noise. Matching samples do not establish a unique source waveform. Changing the sampling clock can separate these two candidates without physically changing the source frequency. The graph's continuous lines are candidate curves; the recorded points come from the exact CLI sampling result, with rounded display values.

With the source checkout and Python 3.12 or 3.13:

```sh
python -B examples/build_lesson.py NEW_OUTPUT_DIR
python -B -m athena_sampling truth 7 10 --count 6
python -B -m unittest discover -s tests -v
```

The builder writes three HTML files and a rebuild digest to a new directory. The CLI's `init`, `prompt`, `answer`, `status`, `verify`, `freeze`, and `restore` support optional local recorded practice. Its later formal item requires the local 24-hour timer. The time is the computer's own clock, not an independently observed intervention or proof of retention. `rehearse-delay` is explicitly not timed evidence.

If keeping your own attempt data, use a trusted private local directory **outside any Git repository and shared folder**. Keep workspaces and snapshots there. For portable checkout setup and the short local command sequence, see the [Chinese quick start](QUICKSTART.zh-CN.md). This prerelease does not assert measured learning gains.
