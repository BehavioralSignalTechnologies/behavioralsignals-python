from typing import Literal
from pathlib import Path
from collections.abc import Iterator

from .base import BaseClient, StreamingResults
from .models import (
    EndOfTurn,
    ProcessItem,
    ResultResponse,
    StreamingOptions,
    ProcessListParams,
    ProcessListResponse,
    VideoResultResponse,
    DeepfakeAudioUploadParams,
    DeepfakeS3UrlUploadParams,
)
from .generated import api_pb2 as pb
from .generated import api_pb2_grpc as pb_grpc


class Deepfakes(BaseClient):
    def upload_audio(
        self,
        file_path: str,
        name: str | None = None,
        embeddings: bool = False,
        enable_generator_detection: bool = False,
        meta: str | None = None,
        skip_diarization: bool = False,
        store: bool | None = None,
        delete_after_fetch: bool | None = None,
    ) -> ProcessItem:
        """Uploads an audio file for processing and returns the process item.

        Args:
            file_path (str): Path to the audio file to upload.
            name (str, optional): Optional name for the job request. Defaults to filename.
            embeddings (bool): Whether to include speaker embeddings. Defaults to False.
            enable_generator_detection (bool): Whether to include prediction for the source of the deepfake (generator model). Defaults to False.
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
        params = DeepfakeAudioUploadParams(
            file_path=file_path,
            name=name,
            embeddings=embeddings,
            meta=meta,
            skip_diarization=skip_diarization,
            store=store,
            delete_after_fetch=delete_after_fetch,
            enable_generator_detection=enable_generator_detection,
        )

        # Use provided name or default to filename
        job_name = params.name or Path(params.file_path).name

        with open(params.file_path, "rb") as audio_file:
            files = {"file": audio_file}
            data = {
                "name": job_name,
                "embeddings": params.embeddings,
                "enable_generator_detection": params.enable_generator_detection,
            }

            if params.meta:
                data["meta"] = params.meta

            if params.skip_diarization:
                data["skipDiarization"] = True

            if params.store is not None:
                data["store"] = params.store

            if params.delete_after_fetch is not None:
                data["deleteAfterFetch"] = params.delete_after_fetch

            data = self._send_request(
                path=f"detection/{self._client_path}processes/audio",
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
        enable_generator_detection: bool = False,
        meta: str | None = None,
        skip_diarization: bool = False,
        store: bool | None = None,
        delete_after_fetch: bool | None = None,
    ) -> ProcessItem:
        """Uploads an S3 presigned url pointing to an audio file and returns the process item.

        Args:
            url (str): The S3 presigned url.
            name (str, optional): Optional name for the job request. Defaults to filename.
            embeddings (bool): Whether to include speaker embeddings. Defaults to False.
            enable_generator_detection (bool): Whether to include prediction for the source of the deepfake (generator model). Defaults to False.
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
        params = DeepfakeS3UrlUploadParams(
            url=url,
            name=name,
            embeddings=embeddings,
            meta=meta,
            skip_diarization=skip_diarization,
            store=store,
            delete_after_fetch=delete_after_fetch,
            enable_generator_detection=enable_generator_detection,
        )

        # Use provided name or default to filename
        job_name = params.name

        payload = {
            "url": params.url,
            "name": job_name,
            "embeddings": params.embeddings,
            "enable_generator_detection": params.enable_generator_detection,
        }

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
            path=f"detection/{self._client_path}processes/s3-presigned-url",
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
            path=f"detection/{self._client_path}processes",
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
            path=f"detection/{self._client_path}processes/{pid}",
            method="GET",
        )

        return ProcessItem(**data)

    def get_result(self, pid: int) -> ResultResponse:
        """Retrieves the result of a completed process by its ID.

        Args:
            pid (int): The process ID for which to retrieve the result
        Returns:
            ResultResponse: The result response containing the results of the specified process.
        """
        data = self._send_request(
            path=f"detection/{self._client_path}processes/{pid}/results",
            method="GET",
        )
        return ResultResponse(**data)

    def wait_for_result(self, pid: int, timeout: float | None = None) -> ResultResponse:
        """Waits for a process to finish and returns its result.

        Checks the process status until processing is complete, then returns the result.

        Args:
            pid (int): The process ID to wait for.
            timeout (float, optional): Maximum seconds to wait. Defaults to None (no limit).
        Returns:
            ResultResponse: The result response containing the results of the specified process.
        Raises:
            TimeoutError: If the process has not finished within `timeout` seconds.
            RuntimeError: If the process failed or could not run (e.g. insufficient credits).
            requests.RequestException: On network errors. Connection errors and timeouts are
                retried until `timeout` runs out.
        """
        self._wait_for_process(self.get_process, pid, timeout)
        return self.get_result(pid)

    def delete_process(self, pid: int, keep_results: bool = False) -> None:
        """Deletes a finished audio process.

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
            path=f"detection/{self._client_path}processes/{pid}",
            method="DELETE",
            data={"keepResults": "true"} if keep_results else None,
        )

    def upload_video(
        self,
        file_path: str,
        name: str | None = None,
        embeddings: bool = False,
        enable_generator_detection: bool = False,
        meta: str | None = None,
        skip_diarization: bool = False,
        store: bool | None = None,
        delete_after_fetch: bool | None = None,
    ) -> ProcessItem:
        """Uploads a video file for deepfake detection and returns the process item.

        Args:
            file_path (str): Path to the video file to upload.
            name (str, optional): Optional name for the job request. Defaults to filename.
            embeddings (bool): Whether to include speaker and deepfake embeddings in the audio results. Defaults to False.
            enable_generator_detection (bool): Whether to include prediction for the source of the deepfake (generator model) in the audio results. Defaults to False.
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
        params = DeepfakeAudioUploadParams(
            file_path=file_path,
            name=name,
            embeddings=embeddings,
            meta=meta,
            skip_diarization=skip_diarization,
            store=store,
            delete_after_fetch=delete_after_fetch,
            enable_generator_detection=enable_generator_detection,
        )

        # Use provided name or default to filename
        job_name = params.name or Path(params.file_path).name

        with open(params.file_path, "rb") as video_file:
            files = {"file": video_file}
            data = {
                "name": job_name,
                "embeddings": params.embeddings,
                "enable_generator_detection": params.enable_generator_detection,
            }

            if params.meta:
                data["meta"] = params.meta

            if params.skip_diarization:
                data["skipDiarization"] = True

            if params.store is not None:
                data["store"] = params.store

            if params.delete_after_fetch is not None:
                data["deleteAfterFetch"] = params.delete_after_fetch

            data = self._send_request(
                path=f"detection/{self._client_path}processes/video",
                method="POST",
                files=files,
                data=data,
            )

        return ProcessItem(**data)

    def upload_s3_presigned_video_url(
        self,
        url: str,
        name: str | None = None,
        embeddings: bool = False,
        enable_generator_detection: bool = False,
        meta: str | None = None,
        skip_diarization: bool = False,
        store: bool | None = None,
        delete_after_fetch: bool | None = None,
    ) -> ProcessItem:
        """Uploads an S3 presigned url pointing to a video file and returns the process item.

        Args:
            url (str): The S3 presigned url.
            name (str, optional): Optional name for the job request.
            embeddings (bool): Whether to include speaker and deepfake embeddings in the audio results. Defaults to False.
            enable_generator_detection (bool): Whether to include prediction for the source of the deepfake (generator model) in the audio results. Defaults to False.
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
        params = DeepfakeS3UrlUploadParams(
            url=url,
            name=name,
            embeddings=embeddings,
            meta=meta,
            skip_diarization=skip_diarization,
            store=store,
            delete_after_fetch=delete_after_fetch,
            enable_generator_detection=enable_generator_detection,
        )

        # Use provided name or default to filename
        job_name = params.name

        payload = {
            "url": params.url,
            "name": job_name,
            "embeddings": params.embeddings,
            "enable_generator_detection": params.enable_generator_detection,
        }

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
            path=f"detection/{self._client_path}processes/s3-presigned-video-url",
            method="POST",
            json=payload,
            headers=headers,
        )

        return ProcessItem(**response)

    def list_video_processes(
        self,
        page: int = 0,
        page_size: int = 1000,
        sort: Literal["asc", "desc"] = "asc",
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> ProcessListResponse:
        """Lists all video deepfake detection processes for the authenticated user.

        Args:
            page (int): Page number for pagination (default is 0).
            page_size (int): Number of processes per page (default is 1000).
            sort (str): Sort order for the processes, should be "asc" or "desc". Defaults to "asc".
            start_date (str, optional: Filter processes created on or after this date (YYYY-MM-DD).
            end_date (str, optional): Filter processes created before this date (YYYY-MM-DD).
        Returns:
            ProcessListResponse: A list of video processes associated with the user.
        """

        query_params = ProcessListParams(
            page=page, page_size=page_size, sort=sort, start_date=start_date, end_date=end_date
        ).model_dump(by_alias=True, exclude_none=True)

        data = self._send_request(
            path=f"detection/{self._client_path}processes/video",
            method="GET",
            data=query_params,
        )

        return ProcessListResponse(processes=data)

    def get_video_process(self, pid: int) -> ProcessItem:
        """Retrieves details of a specific video process by its ID.

        Args:
            pid (int): The process ID to retrieve.
        Returns:
            ProcessItem: The process item containing details about the specified process.
        """

        data = self._send_request(
            path=f"detection/{self._client_path}processes/video/{pid}",
            method="GET",
        )

        return ProcessItem(**data)

    def get_video_result(self, pid: int) -> VideoResultResponse:
        """Retrieves the result of a completed video process by its ID.

        The response contains separate result lists for the audio track
        (``audio_results``) and the video frames (``video_results``).

        Args:
            pid (int): The process ID for which to retrieve the result
        Returns:
            VideoResultResponse: The result response containing audio and video results.
        """
        data = self._send_request(
            path=f"detection/{self._client_path}processes/video/{pid}/results",
            method="GET",
        )
        return VideoResultResponse(**data)

    def wait_for_video_result(self, pid: int, timeout: float | None = None) -> VideoResultResponse:
        """Waits for a video process to finish and returns its result.

        Checks the process status until processing is complete, then returns the result.

        Args:
            pid (int): The video process ID to wait for.
            timeout (float, optional): Maximum seconds to wait. Defaults to None (no limit).
        Returns:
            VideoResultResponse: The result response containing audio and video results.
        Raises:
            TimeoutError: If the process has not finished within `timeout` seconds.
            RuntimeError: If the process failed or could not run (e.g. insufficient credits).
            requests.RequestException: On network errors. Connection errors and timeouts are
                retried until `timeout` runs out.
        """
        self._wait_for_process(self.get_video_process, pid, timeout)
        return self.get_video_result(pid)

    def delete_video_process(self, pid: int, keep_results: bool = False) -> None:
        """Deletes a finished video process.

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
            path=f"detection/{self._client_path}processes/video/{pid}",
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
            lambda channel: pb_grpc.BehavioralStreamingApiStub(channel).DeepfakeDetection(
                _request_generator()
            ),
        )
