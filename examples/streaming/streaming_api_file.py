import json
import argparse

from dotenv import load_dotenv

from behavioralsignals import Client, StreamingOptions
from behavioralsignals.utils import print_results, make_audio_stream


def parse_args():
    parser = argparse.ArgumentParser(description="Behavioral Signals API Client Example")
    parser.add_argument(
        "--file_path", type=str, required=True, help="Path to the audio file to send"
    )
    parser.add_argument(
        "--output", type=str, default="output.json", help="Path to save the output JSON file"
    )
    parser.add_argument(
        "--api",
        type=str,
        default="behavioral",
        choices=["behavioral", "deepfakes"],
        help="API to use for streaming",
    )
    parser.add_argument(
        "--response_level",
        type=str,
        default="segment",
        choices=["segment", "utterance", "all"],
        help="Level of response granularity",
    )

    parser.add_argument(
        "--focus",
        type=str,
        help="Comma-separated labels to focus on, e.g. angry,low_confidence (behavioral only)",
    )
    parser.add_argument(
        "--sensitivity",
        type=str,
        default="default",
        choices=["low", "default", "high"],
        help="Focus sensitivity",
    )
    parser.add_argument(
        "--continuous",
        type=str,
        help="Comma-separated continuous values, e.g. valence,arousal (behavioral only)",
    )
    parser.add_argument(
        "--embeddings",
        action="store_true",
        help="Include the behavioral embeddings; needed by --focus negative_tone (behavioral only)",
    )

    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    file_path, output = args.file_path, args.output

    # Step 1. Initialize the client with your user ID and API key
    load_dotenv()
    client = Client()

    # Step 2. Read the audio file, and wrap it inside an iterator of chunks
    audio_stream, sample_rate = make_audio_stream(file_path, chunk_size=0.25)
    options = StreamingOptions(
        sample_rate=sample_rate,
        encoding="LINEAR_PCM",
        level=args.response_level,
        focus=args.focus.split(",") if args.focus and args.api == "behavioral" else None,
        sensitivity=args.sensitivity,
        continuous=args.continuous.split(",")
        if args.continuous and args.api == "behavioral"
        else None,
        embeddings=args.embeddings and args.api == "behavioral",
    )

    if args.api == "behavioral":
        responses = client.behavioral.stream_audio(audio_stream=audio_stream, options=options)
    else:
        responses = client.deepfakes.stream_audio(audio_stream=audio_stream, options=options)

    output_data = []
    for resp in responses:
        print_results(resp.results)
        resp_data = resp.model_dump()
        output_data.append(resp_data)

    with open(output, "w") as f:
        json.dump(output_data, f, indent=4)

    print(f"Results saved to {output}")
