"""A simple example script demonstrating how to use the Behavioral Signals API client.
This script uses the batch API. The batch API works as follows:
    1. Submit your audio and retrieve a process ID (pid).
    2. Wait for processing to finish and retrieve the results using this pid.

In this example, `wait_for_result` checks the status of the process until it is done.
Script adapted by: https://github.com/BehavioralSignalTechnologies/oliver_api/blob/main/send_data_to_api.py
"""

import json
import argparse

from dotenv import load_dotenv

from behavioralsignals import Client, Deepfakes, Behavioral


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
        help="API to use for processing",
    )
    parser.add_argument(
        "--embeddings",
        action="store_true",
        help="Whether to include embeddings in the output",
    )
    parser.add_argument(
        "--skip_diarization",
        action="store_true",
        help="Score the audio without diarization, in pieces of at most 15 seconds",
    )
    parser.add_argument(
        "--no_store",
        action="store_true",
        help="Delete the file once it is processed; the results are kept",
    )
    parser.add_argument(
        "--delete_after_fetch",
        action="store_true",
        help="Delete the job one hour after its results are first fetched",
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

    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    file_path, output = args.file_path, args.output

    # Step 1. Initialize the client with your user ID and API key
    load_dotenv()
    base_client = Client()

    # Step 2. Send the audio file for processing
    if args.api == "behavioral":
        client: Behavioral | Deepfakes = base_client.behavioral
    else:
        client = base_client.deepfakes
    upload_response = client.upload_audio(
        file_path=file_path,
        embeddings=args.embeddings,
        skip_diarization=args.skip_diarization,
        store=False if args.no_store else None,
        delete_after_fetch=args.delete_after_fetch or None,
    )
    pid = upload_response.pid
    print(f"Sent audio for processing! Process ID (pid): {pid}")

    # Step 3. Wait until processing is complete and get the results
    print("Processing audio...")
    if isinstance(client, Behavioral) and (args.focus or args.continuous):
        focus = args.focus.split(",") if args.focus else None
        continuous = args.continuous.split(",") if args.continuous else None
        result = client.wait_for_result(
            pid=pid, focus=focus, sensitivity=args.sensitivity, continuous=continuous
        )
    else:
        result = client.wait_for_result(pid=pid)
    print("Processing complete!")

    # Step 4. Save the results to the output file
    with open(output, "w") as f:
        json.dump(result.model_dump(), f, indent=4)
    print(f"Results saved to {output}")
