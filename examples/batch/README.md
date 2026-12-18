# Batch Mode Examples

This directory illustrates how a user would interact with the batch mode of Behavioral Signals API through the Python SDK.
There are two main examples, which are displayed below.

Before running the scripts, ensure you have set up your environment correctly (note: we use [Astral's uv](https://docs.astral.sh/uv/) as the default package manager):
```bash
uv venv -p python3.10 venv
source venv/bin/activate

uv pip install behavioralsignals python-dotenv
```

For convenience, all of our examples read your API key from the environment variable `BEHAVIORALSIGNALS_API_KEY`.
You can either set them in your shell:
```bash
export BEHAVIORALSIGNALS_API_KEY=your_api_key
```

or create a `.env` file in the same directory as the scripts with the following content, which will be automatically loaded by the examples:
```bash
BEHAVIORALSIGNALS_API_KEY=your_api_key
```

## Submit file

The `batch_api_polling.py` is a simple script that submits and audio file to the Behavioral Signals API and then waits for the results with `wait_for_result`.
```bash
python batch_api_polling.py --file_path audio.wav --output audio_results.json --api behavioral
```
With the `--api` argument you can specify which API to use (either `behavioral` or `deepfakes`). You can also set the `--embeddings` flag to include speaker and behavioral/deepfake embeddings in the output.

The results are saved to `audio_results.json` file once they are ready.

Add `--skip_diarization` to score the audio without diarization: it is cut into pieces of at most 15 seconds and each piece is scored as one utterance, with no speaker labels or transcript in the results:
```bash
python batch_api_polling.py --file_path audio.wav --output audio_results.json --api behavioral --skip_diarization
```

For the behavioral API, add `--focus` to also get focus results for the labels you care about (`--sensitivity` is optional):
```bash
python batch_api_polling.py --file_path audio.wav --output audio_results.json --focus angry,low_confidence --sensitivity high
```

Add `--continuous` to also get continuous valence and arousal for every utterance:
```bash
python batch_api_polling.py --file_path audio.wav --output audio_results.json --continuous valence,arousal
```

Add `--no_store` to delete the file once it is processed, or `--delete_after_fetch` to delete the job one hour after its results are first fetched. `video_deepfake_polling.py` takes the same flags, and `streaming_api_file.py` takes `--no_store`.

## Video deepfake detection

The `video_deepfake_polling.py` script submits a video file to the Deepfakes API for video deepfake detection and waits for the results with `wait_for_video_result`.
```bash
python video_deepfake_polling.py --file_path video.mp4 --output video_results.json
```

Video deepfake detection is available in batch mode only. Unlike the audio results, the video result response splits the results into two lists — `audio_results` (deepfake detection on the audio track) and `video_results` (deepfake detection on the video frames) — and both are saved to the output JSON file.

## Evaluation from HuggingFace 🤗 Dataset

We also provide `batch_upload_dataset.py`, which demonstrates how to upload a dataset from HuggingFace 🤗 and evaluate it using the Behavioral Signals API.

For the purposes of this example, we have uploaded a sample dataset of 22 audio files to our [HuggingFace repository](https://huggingface.co/datasets/behavioralsignals/deepfake-detection-demo).
The dataset contains 1 spoofed ("deepfake") and 1 genuine ("bonafide") audio file for 11 different languages.

First, make sure you install some additional dependencies required for dataset handling:
```bash
uv pip install "datasets<4.0.0" soundfile librosa tqdm
```

Then, run the script to upload the dataset and evaluate it:
```bash
python batch_upload_dataset.py
```

The script will upload the dataset to the Behavioral Signals API and evaluate the generated results, printing the classification confusion matrix to the console.