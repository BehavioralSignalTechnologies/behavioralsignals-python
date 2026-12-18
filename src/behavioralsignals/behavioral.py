from typing import Literal
from pathlib import Path
from collections.abc import Iterator

from .base import BaseClient, StreamingResults
from .models import (
    EndOfTurn,
    ProcessItem,
    ResultResponse,
    StreamingOptions,
    AudioUploadParams,
    ProcessListParams,
    S3UrlUploadParams,
    ProcessListResponse,
)
from .generated import api_pb2 as pb
from .generated import api_pb2_grpc as pb_grpc


class Behavioral(BaseClient):
    def upload_audio(
        self,
        file_path: str,
        name: str | None = None,
        embeddings: bool = False,
        meta: str | None = None,
        skip_diarization: bool = False,
        store: bool | None = None,
        delete_after_fetch: bool | None = None,
    ) -> ProcessItem:
        """Uploads an audio file for processing and returns the process item.

        Args:
            file_path (str): Path to the audio file to upload.
            name (str, optional): Optional name for the job request. Defaults to filename.
            embeddings (bool): Whether to include speaker and behavioral embeddings. Defaults to False.
            meta (str, optional): Metadata json containing any extra user-defined metadata.
            skip_diarization (bool): Score the audio without diarization: it is cut into the fewest equal
                pieces of at most 15 seconds, each scored whole as one utterance. The result has no speaker
                split, transcript or language, and no speaker embeddings. Defaults to False.
            store (bool, optional): Whether to keep the audio once the job ends. With False, the audio is
                deleted when the job ends and the results are kept. Defaults to the account's setting.
            delete_after_fetch (bool, optional): Whether to delete the job, its results and its audio one
                hour after the results are first fetched. Defaults to the account's setting.
        Returns:
            ProcessItem: The process item containing details about the submitted process.
        """
        # Create and validate parameters
        params = AudioUploadParams(
            file_path=file_path,
            name=name,
            embeddings=embeddings,
            meta=meta,
            skip_diarization=skip_diarization,
            store=store,
            delete_after_fetch=delete_after_fetch,
        )

        # Use provided name or default to filename
        job_name = params.name or Path(params.file_path).name

        with open(params.file_path, "rb") as audio_file:
            files = {"file": audio_file}
            data = {"name": job_name, "embeddings": params.embeddings}

            if params.meta:
                data["meta"] = params.meta

            if params.skip_diarization:
                data["skipDiarization"] = True

            if params.store is not None:
                data["store"] = params.store

            if params.delete_after_fetch is not None:
                data["deleteAfterFetch"] = params.delete_after_fetch

            data = self._send_request(
                path=f"{self._client_path}processes/audio",
                method="POST",
                files=files,
                data=data,
            )

        return ProcessItem(**data)

    def upload_s3_presigned_url(
        self,
        url: str,
        name: str | None = None,
        embeddings: bool = False,
        meta: str | None = None,
        skip_diarization: bool = False,
        store: bool | None = None,
        delete_after_fetch: bool | None = None,
    ) -> ProcessItem:
        """Uploads an S3 presigned url pointing to an audio file and returns the process item.

        Args:
            url (str): The S3 presigned url.
            name (str, optional): Optional name for the job request. Defaults to filename.
            embeddings (bool): Whether to include speaker and behavioral embeddings. Defaults to False.
            meta (str, optional): Metadata json containing any extra user-defined metadata.
            skip_diarization (bool): Score the audio without diarization: it is cut into the fewest equal
                pieces of at most 15 seconds, each scored whole as one utterance. The result has no speaker
                split, transcript or language, and no speaker embeddings. Defaults to False.
            store (bool, optional): Whether to keep the audio once the job ends. With False, the audio is
                deleted when the job ends and the results are kept. Defaults to the account's setting.
            delete_after_fetch (bool, optional): Whether to delete the job, its results and its audio one
                hour after the results are first fetched. Defaults to the account's setting.
        Returns:
            ProcessItem: The process item containing details about the submitted process.
        """
        # Create and validate parameters
        params = S3UrlUploadParams(
            url=url,
            name=name,
            embeddings=embeddings,
            meta=meta,
            skip_diarization=skip_diarization,
            store=store,
            delete_after_fetch=delete_after_fetch,
        )

        # Use provided name or default to filename
        job_name = params.name

        payload = {"url": params.url, "name": job_name, "embeddings": params.embeddings}

        if params.meta:
            payload["meta"] = params.meta

        if params.skip_diarization:
            payload["skipDiarization"] = True

        if params.store is not None:
            payload["store"] = params.store

        if params.delete_after_fetch is not None:
            payload["deleteAfterFetch"] = params.delete_after_fetch

        headers = {"content-type": "application/json"}

        response = self._send_request(
            path=f"{self._client_path}processes/s3-presigned-url",
            method="POST",
            json=payload,
            headers=headers,
        )

        return ProcessItem(**response)

    def list_processes(
        self,
        page: int = 0,
        page_size: int = 1000,
        sort: Literal["asc", "desc"] = "asc",
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> ProcessListResponse:
        """Lists all processes for the authenticated user.

        Args:
            page (int): Page number for pagination (default is 0).
            page_size (int): Number of processes per page (default is 1000).
            sort (str): Sort order for the processes, should be "asc" or "desc". Defaults to "asc".
            start_date (str, optional: Filter processes created on or after this date (YYYY-MM-DD).
            end_date (str, optional): Filter processes created before this date (YYYY-MM-DD).
        Returns:
            ProcessListResponse: A list of processes associated with the user.
        """

        query_params = ProcessListParams(
            page=page, page_size=page_size, sort=sort, start_date=start_date, end_date=end_date
        ).model_dump(by_alias=True, exclude_none=True)

        data = self._send_request(
            path=f"{self._client_path}processes",
            method="GET",
            data=query_params,
        )

        return ProcessListResponse(processes=data)

    def get_process(self, pid: int) -> ProcessItem:
        """Retrieves details of a specific process by its ID.

        Args:
            pid (int): The process ID to retrieve.
        Returns:
            ProcessItem: The process item containing details about the specified process.
        """

        data = self._send_request(
            path=f"{self._client_path}processes/{pid}",
            method="GET",
        )

        return ProcessItem(**data)

    def get_result(
        self,
        pid: int,
        focus: list[str] | None = None,
        sensitivity: Literal["low", "default", "high"] = "default",
        continuous: list[str] | None = None,
    ) -> ResultResponse:
        """Retrieves the result of a completed process by its ID.

        Args:
            pid (int): The process ID for which to retrieve the result
            focus (list[str], optional): Labels to focus on, e.g. ["angry", "low_confidence"].
                Adds a "focus" result when a label is likely but not the predicted one.
            sensitivity (str, optional): Focus sensitivity: "low", "default" or "high".
            continuous (list[str], optional): Continuous values, e.g. ["valence", "arousal"].
                Adds a "continuous_<name>" result with a score in [-1, 1].
        Returns:
            ResultResponse: The result response containing the results of the specified process.
        """
        params: dict[str, str] = {}
        if focus is not None:
            params.update(focus=",".join(focus), sensitivity=sensitivity)
        if continuous is not None:
            params["continuous"] = ",".join(continuous)
        data = self._send_request(
            path=f"{self._client_path}processes/{pid}/results",
            method="GET",
            data=params or None,
        )
        return ResultResponse(**data)

    def wait_for_result(
        self,
        pid: int,
        timeout: float | None = None,
        focus: list[str] | None = None,
        sensitivity: Literal["low", "default", "high"] = "default",
        continuous: list[str] | None = None,
    ) -> ResultResponse:
        """Waits for a process to finish and returns its result.

        Checks the process status until processing is complete, then returns the result.

        Args:
            pid (int): The process ID to wait for.
            timeout (float, optional): Maximum seconds to wait. Defaults to None (no limit).
            focus (list[str], optional): Labels to focus on (see `get_result`).
            sensitivity (str, optional): Focus sensitivity: "low", "default" or "high".
            continuous (list[str], optional): Continuous values (see `get_result`).
        Returns:
            ResultResponse: The result response containing the results of the specified process.
        Raises:
            TimeoutError: If the process has not finished within `timeout` seconds.
            RuntimeError: If the process failed or could not run (e.g. insufficient credits).
            requests.RequestException: On network errors. Connection errors and timeouts are
                retried until `timeout` runs out.
        """
        self._wait_for_process(self.get_process, pid, timeout)
        return self.get_result(pid, focus, sensitivity, continuous)

    def delete_process(self, pid: int, keep_results: bool = False) -> None:
        """Deletes a finished process.

        Deletes the stored file and, unless `keep_results` is True, the results, name, source and meta.
        The process ID, date, duration and status stay, for billing. Without `keep_results`, the
        process then has status `ProcessStatus.DELETED` (-4), and getting its results fails with
        status code 410.

        Args:
            pid (int): The process ID to delete.
            keep_results (bool): Delete only the stored file and keep the results. Defaults to False.
        Raises:
            BehavioralSignalsError: With status code 409 if the process is still pending or
                processing, 404 if there is no such process.
        """
        self._send_request(
            path=f"{self._client_path}processes/{pid}",
            method="DELETE",
            data={"keepResults": "true"} if keep_results else None,
        )

    def stream_audio(
        self, audio_stream: Iterator[bytes | EndOfTurn], options: StreamingOptions
    ) -> StreamingResults:
        def _request_generator() -> Iterator[pb.AudioStream]:
            # Streaming API always requires the first message to contain
            # the audio configuration and authentication details
            audio_config = options.to_pb_config()
            req = pb.AudioStream(
                cid=self._stream_cid,
                x_auth_token=self.config.api_key,
                config=audio_config,
            )
            yield req

            for chunk in audio_stream:
                if isinstance(chunk, EndOfTurn):
                    yield pb.AudioStream(
                        cid=self._stream_cid,
                        x_auth_token=self.config.api_key,
                        end_of_turn=True,
                    )
                    continue
                yield pb.AudioStream(
                    cid=self._stream_cid,
                    x_auth_token=self.config.api_key,
                    audio_content=chunk,
                )

        return StreamingResults(
            self._get_channel_context,
            lambda channel: pb_grpc.BehavioralStreamingApiStub(channel).StreamAudio(
                _request_generator()
            ),
        )
