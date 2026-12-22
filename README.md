# Behavioral Signals API Python SDK

<p align="center">
  <img src="https://raw.githubusercontent.com/BehavioralSignalTechnologies/behavioralsignals-python/main/assets/logo.png" alt="Behavioral Signal Technologies"/>
</p>

<div align="center">

[![Discord](https://badgen.net/discord/members/fxjRrbMH3Q/?color=8978cc&icon=discord)](https://discord.com/invite/fxjRrbMH3Q)
[![Twitter](https://badgen.net/badge/b/behavioralsignals/icon?icon=twitter&label&color=black)](https://x.com/behaviorsignals)
[![readme.io](https://badgen.net/badge/readme.io/Documentation/?color=black)](https://docs.behavioralsignals.com/)
[![CI](https://github.com/BehavioralSignalTechnologies/behavioralsignals-python/actions/workflows/ci.yml/badge.svg)](https://github.com/BehavioralSignalTechnologies/behavioralsignals-python/actions/workflows/ci.yml)
[![Coverage](https://raw.githubusercontent.com/BehavioralSignalTechnologies/behavioralsignals-python/python-coverage-comment-action-data/badge.svg)](https://github.com/BehavioralSignalTechnologies/behavioralsignals-python/tree/python-coverage-comment-action-data)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![Checked with mypy](https://www.mypy-lang.org/static/mypy_badge.svg)](https://mypy-lang.org/)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)
[![PyPI](https://badgen.net/pypi/v/behavioralsignals)](https://pypi.org/project/behavioralsignals/)
[![Status](https://img.shields.io/pypi/status/behavioralsignals)](https://pypi.org/project/behavioralsignals/)
[![Downloads](https://badgen.net/pypi/dm/behavioralsignals)](https://pypistats.org/packages/behavioralsignals)
[![Python](https://badgen.net/pypi/python/behavioralsignals)](https://pypi.org/project/behavioralsignals/)
[![License](https://badgen.net/badge/license/Apache-2.0/blue)](https://github.com/BehavioralSignalTechnologies/behavioralsignals-python/blob/main/LICENSE)
[![Contributor Covenant](https://badgen.net/badge/Contributor%20Covenant/2.1/4baaaa)](https://github.com/BehavioralSignalTechnologies/behavioralsignals-python/blob/main/CODE_OF_CONDUCT.md)

</div>

Official Python SDK for the [Behavioral Signals API](https://docs.behavioralsignals.com/).

Estimate behavioral signals from speech and detect deepfake speech using batch and real-time audio APIs. Experimental video deepfake detection is also available in batch mode.

[Python SDK Documentation](https://docs.behavioralsignals.com/docs/behavioral-signals-python-sdk) ·
[Examples](examples/) ·
[PyPI](https://pypi.org/project/behavioralsignals/) ·
[Contributing](CONTRIBUTING.md)

## Features

- **Behavioral Analysis** — estimate behavioral signals from speech in batch and real-time streaming modes
- **Deepfake Detection** — detect synthetic or manipulated speech in batch and real-time streaming modes
- **Video Deepfake Detection (Experimental, Batch Only)** — analyze both the video frames and audio track of supported video files
- **Core Speech Attributes (Batch Only)** — automatic speech recognition (ASR), speaker diarization, and language identification
- **Embeddings** — retrieve speaker and behavioral embeddings from the Behavioral API, or speaker and deepfake embeddings from the Deepfakes API
- **S3 Input** — submit audio and video using S3 presigned URLs
- **MCP Server** — use Behavioral Signals from MCP-compatible AI assistants

## Quickstart

### Install

```bash
pip install behavioralsignals
```

Requires Python 3.10 or later.

### Configure credentials

Create an account and API key in the [Behavioral Signals portal](https://portal.behavioralsignals.com/).

Set your API key as an environment variable:

```bash
export BEHAVIORALSIGNALS_API_KEY="your_api_key"
```

The SDK will pick it up automatically:

```python
from behavioralsignals import Client

client = Client()
```

You can also pass the key directly:

```python
client = Client(api_key="your_api_key")
```

The API key is enough: the API knows which client it belongs to. A client ID (CID) still works if you
pass one, as `Client("your_cid", "your_api_key")` or the `BEHAVIORALSIGNALS_CID` environment variable,
but you don't need it.

### Analyze audio

```python
from behavioralsignals import Client
from behavioralsignals.utils import print_results

client = Client()

process = client.behavioral.upload_audio(file_path="audio.wav")
result = client.behavioral.wait_for_result(
    pid=process.pid,
    timeout=600,
)

print_results(result.results)
```

`upload_audio()` returns a process with a unique process ID (`pid`). `wait_for_result()` polls until processing completes and returns the analysis result.

`print_results()` prints one line per result: the start and end time in seconds, the task, and the final label with its probability.
Continuous tasks such as `intensity` have no label, only a score, and `asr` has a label without a probability.
For a 10-second clip of one speaker, the output starts like this:

```
0.487 3.001 asr The birch canoe slid on the smooth plank.
0.487 3.001 diarization SPEAKER_00 (100.0%)
0.487 3.001 language en (98.9%)
0.487 3.001 gender female (99.7%)
0.487 3.001 age 18 - 22 (46.8%)
0.487 3.001 emotion sad (70.6%)
...
0.487 3.001 intensity 0.0873
```

Each row also has `prediction`, the list of all labels with their probabilities. Use `result.model_dump()` to get the results as a dictionary.
The result also carries `modelVersion`, the version of the models that produced it.

To include speaker and behavioral embeddings:

```python
process = client.behavioral.upload_audio(
    file_path="audio.wav",
    embeddings=True,
)
```

To score a recording without diarization:

```python
process = client.behavioral.upload_audio(file_path="audio.wav", skip_diarization=True)
```

The audio is cut into the fewest equal pieces of at most 15 seconds (a 40-second recording gives three pieces of about 13.3 seconds), and each piece is scored whole as one utterance.
Use it for recordings of a single speaker turn, such as short pre-segmented clips; for conversations keep the default.
The result has no `diarization`, `asr` or `language` rows, so no speaker labels and no transcript, and with `embeddings=True` only the behavioral embedding (`features`) of each piece, no speaker embedding.
`gender` and `age` come per piece, and a recording shorter than 1 second is still scored. `Deepfakes` takes the same argument.
See [Skip diarization](https://docs.behavioralsignals.com/docs/submit-audio-file#skip-diarization).

### Behavioral outputs

The Behavioral API returns **28 signals** across 10 dimensions: 22 behavioral signals and 6 speaker signals. Each label is its own signal with its own probability.
All ten dimensions are scored together on every utterance longer than 1 second, so one utterance can be *sad + weak + negative + slow + hesitating + withdrawn*, with a voice estimated as female and aged 31 - 45. That gives 4 × 3 × 3 × 3 × 2 × 3 × 2 × 2 × 2 × 4 = **20,736 possible profiles** per utterance.

| Task | What it measures | Labels | # |
|---|---|---|---|
| `emotion` | Basic emotion in the voice | `happy`, `angry`, `sad`, `neutral` | 4 |
| `strength` | Arousal: energy in the voice | `strong`, `weak`, `neutral` | 3 |
| `positivity` | Valence: sentiment of the tone | `positive`, `negative`, `neutral` | 3 |
| `speaking_rate` | How fast the speaker talks, compared to speakers in general, not to their own pace | `fast`, `slow`, `normal` | 3 |
| `hesitation` | Signs of hesitation | `yes`, `no` | 2 |
| `engagement` | Involved or detached tone | `engaged`, `withdrawn`, `neutral` | 3 |
| `whispering` | Whispered speech | `whispering`, `non-whispering` | 2 |
| `shouting` | Shouted speech | `shouting`, `non-shouting` | 2 |
| `gender` | Sex of the speaker, estimated from the voice | `female`, `male` | 2 |
| `age` | Age range of the speaker, estimated from the voice | `18 - 22`, `23 - 30`, `31 - 45`, `46 - 65` | 4 |
| **Total** | | | **28** |

Plus four scores between 0 and 1, which have no labels and are not counted in the 28:
`intensity`, how intense the emotion is (not a score for any one emotion, even when `emotion` is `angry`), `breathiness`, how breathy the voice is, `monotony`, how monotone the delivery is (1 = monotone), and `fluency`, how fluent the speech sounds to a listener.
The quality of the recording comes as four more scores, named `signal_quality.<output>`: `signal_quality.snr` (background noise), `signal_quality.c50` (reverberation), `signal_quality.sdr` (clipping) and `signal_quality.overall`, from 0 to 1 where 1 is clean. `overall` is mostly the worst of the three.
In batch results, utterances of 1 second or less return only `diarization`, `asr` and `language`, unless the audio was sent with `skip_diarization=True`, which returns none of the three (see above). When streaming, every segment gets all the signals and scores, however short it is.
In batch results with diarization (the default), `gender` and `age` are given per speaker: every utterance of a speaker longer than 1 second gets the same values, averaged over the file. When streaming, `gender` and `age` are estimated on each segment.
The other tasks have open-ended values, not fixed labels: `diarization` (a speaker ID such as `SPEAKER_00`), `asr` (the transcript) and `language`. They are not returned with `skip_diarization=True`. With `embeddings=True`, `features` holds the behavioral embedding.
The API also detects non-verbal vocalizations: `laugh`, `sigh`, `cough`, `sneeze` and `scream`. They are not among the 28 signals: each one is returned only when it is detected, with `finalLabel` `yes`, the confidence as the `yes` probability, and its own `startTime` and `endTime` (whole seconds). An event gets the `id` of the utterance it overlaps most; an event in a pause gets an `id` of its own. See [Vocalization events](https://docs.behavioralsignals.com/docs/vocalization-events).
All results of one utterance share its `id`, `startTime` and `endTime`, except vocalization events, which keep their own times. To split results by speaker, use the `diarization` label of each utterance; with `skip_diarization=True` there is no speaker label, as the audio is not diarized ([Skip diarization](https://docs.behavioralsignals.com/docs/submit-audio-file#skip-diarization)). Speaker IDs are generic: the API does not say who is the agent and who is the customer.
The `diarization` result has a probability for every speaker of the recording, highest first, which says how sure the API is about the speaker of that utterance. When two or more speakers talk at once inside the utterance, it also has `overlapDuration` (seconds), `overlapRatio` (share of the utterance) and `overlapSegments`, the intervals with the speakers active in each (requires API 5.16.0).

`neutral` means something different in each task, so always read a label together with its task: `emotion: neutral` means no clear emotion, `strength: neutral` normal energy, `positivity: neutral` neither positive nor negative, and `engagement: neutral` neither engaged nor withdrawn.

`finalLabel` gives one answer per task. For behavioral tasks it is the label with the highest probability.
When you need a score instead of a label, use the probabilities in `prediction`. They are strings, so convert them with `float()`.
For each task in the table they add up to 1, so each label's probability is a score from 0 to 1 that you can track over time, average over a call, or compare against your own threshold.
For example, the `angry` probability of `emotion` is a score for anger. `intensity` is not: it does not say which emotion is intense.
Scores have no `finalLabel`: their `prediction` holds a single `score`.

```python
for item in result.results:
    if item.task == "signal_quality.overall":
        print(item.st, "signal quality:", float(item.prediction[0].score))
```

`positivity` is valence and `strength` is arousal, the two dimensions often used in emotion research. The API gives them as probabilities from 0 to 1. To put them on the usual scale from -1 to 1, subtract the probabilities of the two opposite labels:

```python
for item in result.results:
    if item.task in ("positivity", "strength"):
        scores = {p.label: float(p.posterior) for p in item.prediction}
        if item.task == "positivity":
            print(item.st, "valence", scores["positive"] - scores["negative"])
        else:
            print(item.st, "arousal", scores["strong"] - scores["weak"])
```

The API can also return a valence and an arousal score directly: see [Continuous valence and arousal](#continuous-valence-and-arousal).

All probabilities are model estimates: use them to compare utterances and follow trends, not as exact measurements.

See [Definition of behaviors](https://docs.behavioralsignals.com/docs/definition-of-behaviors) for what each signal means.

## Deepfake Detection

### Audio

Batch deepfake detection follows the same workflow as Behavioral Analysis:

```python
from behavioralsignals import Client
from behavioralsignals.utils import print_results

client = Client()

process = client.deepfakes.upload_audio(file_path="audio.wav")
result = client.deepfakes.wait_for_result(
    pid=process.pid,
    timeout=600,
)

print_results(result.results)
```

To include speaker and deepfake embeddings:

```python
process = client.deepfakes.upload_audio(
    file_path="audio.wav",
    embeddings=True,
)
```

### Experimental Generator Detection

Generator detection is an experimental batch feature that attempts to identify the model used to generate deepfake audio.

```python
process = client.deepfakes.upload_audio(
    file_path="audio.wav",
    enable_generator_detection=True,
)
```

See the [generator detection documentation](https://docs.behavioralsignals.com/docs/generator-detection) for details and supported generators.

### Experimental Video Deepfake Detection

Video deepfake detection is available in **batch mode only** and is currently experimental.

```python
process = client.deepfakes.upload_video(file_path="video.mp4")
result = client.deepfakes.wait_for_video_result(
    pid=process.pid,
    timeout=600,
)
```

Unlike an audio result, a video result contains two separate lists:

- `audio_results` — deepfake detection results for the video's audio track
- `video_results` — deepfake detection results for the video frames

For example:

```python
print_results(result.video_results)
```

You can also submit a video using an S3 presigned URL with `upload_s3_presigned_video_url()` and inspect video processes using `list_video_processes()` and `get_video_process()`.

See the [video deepfake documentation](https://docs.behavioralsignals.com/docs/submit-a-file-for-processing) for supported formats, limits, and the current experimental status.

## Streaming

Both the Behavioral and Deepfakes APIs support real-time **audio** streaming over gRPC.

To stream an audio file:

```python
from behavioralsignals import Client, StreamingOptions
from behavioralsignals.utils import make_audio_stream, print_results

client = Client()

audio_stream, sample_rate = make_audio_stream(
    "audio.wav",
    chunk_size=0.25,
)

options = StreamingOptions(
    sample_rate=sample_rate,
    encoding="LINEAR_PCM",
)

for result in client.behavioral.stream_audio(
    audio_stream=audio_stream,
    options=options,
):
    print_results(result.results)
```

`chunk_size` is specified in **seconds**, so `0.25` corresponds to 250 ms.

Behavioral streams also return [vocalization events](https://docs.behavioralsignals.com/docs/vocalization-events) (`laugh`, `sigh`, `cough`, `sneeze`, `scream`) when they are detected, at both levels: with the segment or utterance they happen in, or in a result of their own during a pause. With the default `level` you receive each event once per level.

`stream_audio()` can also accept your own `Iterator[bytes]`, for example from a microphone or live call.

If you know when the caller's turn has ended, for example from your voice agent's turn detector, yield `END_OF_TURN` (from `behavioralsignals`) from the iterator at that point. The SDK sends it as its own message, with no audio, to tell the server that the turn has ended. Yield it once per turn, and only for a final end of turn, never for a guess. It is sent when your iterator yields it, so an iterator that waits for audio must be woken up to yield it.

To stop a stream early, call `cancel()` on what `stream_audio()` returns. You can call it from another thread; the loop over the results then ends, with no error.

For real-time deepfake detection, use the same interface:

```python
for result in client.deepfakes.stream_audio(
    audio_stream=audio_stream,
    options=options,
):
    print_results(result.results)
```

See the [streaming examples](examples/streaming/) and [streaming documentation](https://docs.behavioralsignals.com/docs/streaming-using-python-sdk) for more.

## Focus

Focus flags behaviors that are likely but not the predicted label, for example anger in an utterance labeled neutral. It is available in the Behavioral API, for batch and streaming.

Labels: `angry`, `happy`, `negative`, `positive`, `slow`, `fast`, `high_stress`, `low_confidence`, `negative_tone`. Sensitivity: `low`, `default` or `high` (flags more).

```python
# Batch
process = client.behavioral.upload_audio(file_path="audio.wav")
result = client.behavioral.wait_for_result(pid=process.pid, focus=["angry", "low_confidence"], sensitivity="high")

# Streaming
options = StreamingOptions(sample_rate=sample_rate, encoding="LINEAR_PCM", focus=["angry", "low_confidence"])
```

Each flag is a result with `task="focus"` and `finalLabel="suspected_<label>"`, with the same time span as the utterance or segment it belongs to.

`negative_tone` is scored per utterance and does not need embeddings. When streaming, set `level="utterance"` or `"all"`. Audio uploaded before `negative_tone` got its own model has no score for it, so upload it again. Otherwise the API returns an error that says so.

```python
process = client.behavioral.upload_audio(file_path="audio.wav")
result = client.behavioral.wait_for_result(pid=process.pid, focus=["negative_tone"])

options = StreamingOptions(sample_rate=sample_rate, encoding="LINEAR_PCM", level="all", focus=["negative_tone"])
```

A stream's focus results are saved with its results: `get_result` returns them, and replaces them if you pass `focus`.

## Continuous valence and arousal

Ask for `continuous` values to get a valence and an arousal score for every utterance (and, in streaming, every segment), from -1 to 1. Unlike Focus there is no threshold: every utterance with behavioral results gets a value. It is available in the Behavioral API, for batch and streaming.

```python
# Batch
result = client.behavioral.wait_for_result(pid=process.pid, continuous=["valence", "arousal"])

# Streaming
options = StreamingOptions(sample_rate=sample_rate, encoding="LINEAR_PCM", continuous=["valence", "arousal"])

for item in result.results:
    if item.task in ("continuous_valence", "continuous_arousal"):
        print(item.st, item.task, float(item.prediction[0].score))
```

Each value is a result with `task="continuous_valence"` or `"continuous_arousal"` and the value in `score`, with the same time span as its utterance or segment. It can be combined with `focus`.

## Available Methods

`client.behavioral` and `client.deepfakes` expose the same methods for audio. Video methods are available only on `client.deepfakes`.

| Method | What it does |
|---|---|
| `upload_audio(file_path, ...)` | Uploads an audio file and returns the process, including its `pid`. All upload methods take `store` and `delete_after_fetch` (see [Choose what the API keeps](#choose-what-the-api-keeps)) |
| `upload_s3_presigned_url(url, ...)` | Submits audio using an S3 presigned URL |
| `wait_for_result(pid, timeout=None)` | Waits for a process to finish and returns its results. Behavioral also takes `focus` and `sensitivity` (see [Focus](#focus)), and `continuous` (see [Continuous valence and arousal](#continuous-valence-and-arousal)) |
| `get_result(pid)` | Returns the results of a finished process. Behavioral also takes `focus`, `sensitivity` and `continuous` |
| `get_process(pid)` | Returns a process and its current status |
| `list_processes(...)` | Lists audio processes |
| `delete_process(pid, keep_results=False)` | Deletes a finished process: its stored file and, unless `keep_results=True`, its results (see [Delete a process](#delete-a-process)) |
| `stream_audio(audio_stream, options)` | Streams audio and yields results as they arrive. The iterator can also yield `END_OF_TURN` when the caller's turn has ended (see [Streaming](#streaming)). Call `cancel()` on what it returns to stop the stream |
| `upload_video(file_path, ...)` | Deepfakes only: uploads a video file |
| `upload_s3_presigned_video_url(url, ...)` | Deepfakes only: submits video using an S3 presigned URL |
| `wait_for_video_result(pid, timeout=None)` | Deepfakes only: waits for a video process to finish and returns its results |
| `get_video_result(pid)` | Deepfakes only: returns the results of a finished video process |
| `get_video_process(pid)` | Deepfakes only: returns a video process and its status |
| `list_video_processes(...)` | Deepfakes only: lists video processes |
| `delete_video_process(pid, keep_results=False)` | Deepfakes only: deletes a finished video process |

Once a batch job is completed, its `ProcessItem` has `processing_seconds` (how long the server worked on it, without upload, queueing and polling) and `completed_at`. This holds for the process that `get_process` and `get_video_process` return, and for each process in the lists that `list_processes` and `list_video_processes` return. Both are `None` for a job that has not completed, and for a job that completed before the API introduced these fields.

`behavioralsignals.utils` also has two helpers: `make_audio_stream(file_path, chunk_size=0.25)` turns an audio file into chunks for `stream_audio()`, and `print_results(items)` prints result rows as shown in [Analyze audio](#analyze-audio).

For detailed parameters and result schemas, see the [full API documentation](https://docs.behavioralsignals.com/).

### Delete a process

Once a process has finished, you can delete it:

```python
client.behavioral.delete_process(process.pid)  # the stored file and the results
client.behavioral.delete_process(process.pid, keep_results=True)  # only the stored file
```

The process ID, date, duration and status stay, for billing. Without `keep_results`, the process
then has status -4 (`ProcessStatus.DELETED` in `behavioralsignals.models`), and getting its results
raises `BehavioralSignalsError` with status code 410. With `keep_results=True`, the status and the
results stay. Deleting a process that is still pending or processing raises
`BehavioralSignalsError` with status code 409.

### Choose what the API keeps

By default your account's settings apply. A request can change them:

```python
# Batch: delete the audio when the job ends, keep the results
process = client.behavioral.upload_audio(file_path="audio.wav", store=False)
# Batch: delete the job one hour after you first get its results
process = client.behavioral.upload_audio(file_path="audio.wav", delete_after_fetch=True)
# Streaming: don't save the results
options = StreamingOptions(sample_rate=16000, encoding="LINEAR_PCM", store=False)
```

The upload methods of `client.deepfakes` take the same two arguments. Getting the results of a
stream that was not saved, or of a job deleted after its fetch, raises `BehavioralSignalsError`
with status code 410.

## Timeouts and Error Handling

### Batch API

Batch HTTP API errors raise `BehavioralSignalsError`. Its `status_code` contains the HTTP status code.

```python
from behavioralsignals import BehavioralSignalsError, Client

client = Client()

try:
    result = client.behavioral.get_result(pid=12345)
except BehavioralSignalsError as error:
    print(error.status_code, error)
```

`wait_for_result()` and `wait_for_video_result()` also raise:

- `TimeoutError` if processing has not finished within the supplied `timeout`
- `RuntimeError` if the process finishes unsuccessfully, for example because of insufficient credits

Network problems raise the usual `requests` exceptions, such as `requests.ConnectionError`.

Each HTTP request also has its own timeout. By default, the SDK allows 10 seconds to connect and up to 60 seconds waiting for the server, or 300 seconds for uploads.

You can customize these limits when creating the client:

```python
client = Client(
    timeout=(10, 120),
    upload_timeout=(10, 900),
)
```

These request timeouts are separate from the overall `timeout` passed to `wait_for_result()`.

> If an upload request times out, the server may still have received the file and started processing it. Check `list_processes()` — or `list_video_processes()` for videos — before uploading the same file again.

### Streaming API

Streaming uses gRPC rather than the batch HTTP API. Streaming failures can therefore raise `grpc.RpcError` instead of `BehavioralSignalsError`.

```python
import grpc

try:
    for result in client.behavioral.stream_audio(
        audio_stream=audio_stream,
        options=options,
    ):
        ...  # handle results
except grpc.RpcError as error:
    print(error.code(), error.details())
```

## Use with AI Assistants (MCP)

The SDK includes an [MCP](https://modelcontextprotocol.io/) server (available since version 0.7.0), so AI assistants such as Claude Code, Codex, Claude Desktop, and Cursor can analyze audio and video files for you.

The setups below start the server with `uvx`, so install [uv](https://docs.astral.sh/uv/) first.

The server reads your API key from `BEHAVIORALSIGNALS_API_KEY`. Your assistant starts the server, so provide it in the assistant's MCP configuration as shown below.

### Claude Code

With the variable set in your shell, run:

```bash
claude mcp add --env BEHAVIORALSIGNALS_API_KEY="$BEHAVIORALSIGNALS_API_KEY" --transport stdio \
  behavioralsignals -- uvx --python ">=3.10" --from "behavioralsignals[mcp]" behavioralsignals-mcp
```

This adds the server to the current project only. Your key stays out of your shell history and out of the repository.

### Codex

With the variable set in your shell, run:

```bash
codex mcp add behavioralsignals --env BEHAVIORALSIGNALS_API_KEY="$BEHAVIORALSIGNALS_API_KEY" \
  -- uvx --python ">=3.10" --from "behavioralsignals[mcp]" behavioralsignals-mcp
```

This adds the server for all your projects in `~/.codex/config.toml`.

### Claude Desktop and Cursor

Add this to `claude_desktop_config.json` (Claude Desktop: **Settings > Developer > Edit Config**) or `~/.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "behavioralsignals": {
      "command": "uvx",
      "args": [
        "--python",
        ">=3.10",
        "--from",
        "behavioralsignals[mcp]",
        "behavioralsignals-mcp"
      ],
      "env": {
        "BEHAVIORALSIGNALS_API_KEY": "your_api_key"
      }
    }
  }
}
```

If the app cannot find `uvx`, use its full path (`which uvx`).

### MCP Tools

The server exposes four tools:

| Tool | What it does |
|---|---|
| `analyze_behavior` | Uploads an audio file or S3 presigned URL for behavioral analysis and returns the results |
| `detect_deepfake` | Uploads an audio or video file, or an S3 presigned URL, for deepfake detection (video is experimental) and returns the results |
| `get_result` | Returns the results of a process, in pages, optionally filtered to specific tasks. Each row has the final label and the probability of every label. Behavioral results can also include [Focus](#focus) rows, with `focus` and `sensitivity`, and [continuous valence and arousal](#continuous-valence-and-arousal) rows, with `continuous` |
| `list_processes` | Lists processes, newest first, including the failure reason when available |

Notes:

- Each upload uses API credits, and files named in MCP tool calls are sent to the Behavioral Signals API.
- Upload tools take `store` and `delete_after_fetch` (see [Choose what the API keeps](#choose-what-the-api-keeps)). With `delete_after_fetch`, the tool's own read of the results starts the hour.
- Upload tools wait up to `wait_seconds` (45 seconds by default, 50 seconds at most). If processing takes longer, they return the process ID so the assistant can check it later with `get_result`.
- Do not commit configuration files containing your API key.

### Running the MCP Server Manually

With `uv` installed, run the server without installing the package:

```bash
uvx --python ">=3.10" --from "behavioralsignals[mcp]" behavioralsignals-mcp
```

Or install the MCP extra with pip:

```bash
pip install "behavioralsignals[mcp]"
behavioralsignals-mcp
```

## Requirements

- Python 3.10+
- A Behavioral Signals account and API key

`ffmpeg` is needed by `make_audio_stream()` for formats other than WAV, such as mp3.

## Documentation and Examples

- [Python SDK Documentation](https://docs.behavioralsignals.com/docs/behavioral-signals-python-sdk)
- [Full API Documentation](https://docs.behavioralsignals.com/)
- [Streaming with the Python SDK](https://docs.behavioralsignals.com/docs/streaming-using-python-sdk)
- [Video Deepfake Detection](https://docs.behavioralsignals.com/docs/submit-a-file-for-processing)
- [Batch Examples](examples/batch/)
- [Streaming Examples](examples/streaming/)
- [AI-friendly Documentation (`llms.txt`)](https://docs.behavioralsignals.com/llms.txt)

## Contributing

Contributions are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for development setup, testing, formatting, and pull request guidelines.

Please report security issues according to [SECURITY.md](SECURITY.md).

## License

Licensed under the Apache License 2.0. See [LICENSE](LICENSE).
