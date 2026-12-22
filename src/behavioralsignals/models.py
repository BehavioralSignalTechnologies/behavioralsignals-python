import json
from enum import IntEnum
from typing import Any, Literal
from pathlib import Path
from datetime import date
from datetime import datetime as datetime_aliased

from pydantic import Field, BaseModel, ConfigDict, computed_field, field_validator

from .generated import api_pb2 as pb


class ProcessStatus(IntEnum):
    """Status codes for process states"""

    PENDING = 0
    PROCESSING = 1
    COMPLETED = 2
    FAILED = -1
    INSUFFICIENT_CREDITS = -2
    DELETED = -4


class APIError(BaseModel):
    code: int
    message: str
    details: dict | None = None


class StreamingOptions(BaseModel):
    sample_rate: int = Field(default=16000, gt=0, description="PCM sample rate (Hz).")
    encoding: Literal["LINEAR_PCM"] = Field(..., description="Audio encoding format.")
    level: Literal["segment", "utterance", "all"] = Field(
        default="segment",
        description="Level of granularity for the streaming results. "
        "Use 'segment' for segment-level results, 'utterance' for utterance-level results. "
        "Use 'all' for both segment and utterance results.",
    )
    focus: list[str] | None = Field(
        default=None,
        description="Behavioral only. Labels to focus on, e.g. ['angry', 'low_confidence']. "
        "Adds a 'focus' result when a label is likely but not the predicted one.",
    )
    sensitivity: Literal["low", "default", "high"] = Field(
        default="default", description="Focus sensitivity: 'high' flags more, 'low' flags fewer."
    )
    continuous: list[str] | None = Field(
        default=None,
        description="Behavioral only. Continuous values, e.g. ['valence', 'arousal']. "
        "Adds a 'continuous_<name>' result with a score in [-1, 1].",
    )
    embeddings: bool = Field(
        default=False,
        description="Behavioral only. Include the behavioral embedding of each segment and utterance "
        "('features' results).",
    )
    store: bool | None = Field(
        default=None,
        description="Whether the API saves the results for later retrieval. Defaults to the account's setting.",
    )

    def to_pb_config(self) -> pb.AudioConfig:
        """Convert the level to a protobuf Level enum."""
        level = {
            "segment": pb.Level.segment,
            "utterance": pb.Level.utterance,
            "all": None,
        }[self.level]

        encoding = {"LINEAR_PCM": pb.AudioEncoding.LINEAR_PCM}[self.encoding]
        config = pb.AudioConfig(sample_rate_hertz=self.sample_rate, encoding=encoding)
        if level is not None:
            config.level = level
        if self.focus is not None:
            config.focus.labels.extend(self.focus)
            config.focus.sensitivity = self.sensitivity
        if self.continuous is not None:
            config.continuous.extend(self.continuous)
        if self.embeddings:
            config.feature_embedding = True
        if self.store is not None:
            config.store = self.store
        return config


class EndOfTurn:
    """Type of END_OF_TURN, the marker `stream_audio()` accepts between audio chunks."""


END_OF_TURN = EndOfTurn()
"""Yield from the `stream_audio()` iterator once, when the caller's turn has ended."""


class AudioUploadParams(BaseModel):
    file_path: str = Field(..., description="Path to the audio file to upload")
    name: str | None = Field(None, description="Optional name for the job request")
    embeddings: bool = Field(
        False, description="Whether to include speaker and behavioral embeddings in the result"
    )
    meta: str | None = Field(
        None, description="Metadata json containing any extra user-defined metadata"
    )
    skip_diarization: bool = Field(
        False,
        description="Score the audio without diarization, in pieces of at most 15 seconds, each one utterance",
    )
    store: bool | None = Field(
        None,
        description="Whether to keep the audio once the job ends. Defaults to the account's setting",
    )
    delete_after_fetch: bool | None = Field(
        None,
        description="Whether to delete the job one hour after its results are first fetched. "
        "Defaults to the account's setting",
    )

    # Optional: Add validation for file path
    @field_validator("file_path")
    @classmethod
    def validate_file_exists(cls, v):
        if not Path(v).exists():
            raise ValueError(f"File does not exist: {v}")
        return v

    @field_validator("meta")
    @classmethod
    def validate_meta_json(cls, v):
        if v is not None:
            try:
                json.loads(v)
            except json.JSONDecodeError:
                raise ValueError("meta must be valid JSON string")
        return v


class S3UrlUploadParams(BaseModel):
    url: str = Field(..., description="The S3 presigned url containing the audio")
    name: str | None = Field(None, description="Optional name for the job request")
    embeddings: bool = Field(
        False, description="Whether to include speaker and behavioral embeddings in the result"
    )
    meta: str | None = Field(
        None, description="Metadata json containing any extra user-defined metadata"
    )
    skip_diarization: bool = Field(
        False,
        description="Score the audio without diarization, in pieces of at most 15 seconds, each one utterance",
    )
    store: bool | None = Field(
        None,
        description="Whether to keep the audio once the job ends. Defaults to the account's setting",
    )
    delete_after_fetch: bool | None = Field(
        None,
        description="Whether to delete the job one hour after its results are first fetched. "
        "Defaults to the account's setting",
    )

    @field_validator("meta")
    @classmethod
    def validate_meta_json(cls, v):
        if v is not None:
            try:
                json.loads(v)
            except json.JSONDecodeError:
                raise ValueError("meta must be valid JSON string")
        return v


class DeepfakeAudioUploadParams(AudioUploadParams):
    enable_generator_detection: bool = Field(
        False,
        description="Whether to include prediction for the source of the deepfake (generator model)",
    )


class DeepfakeS3UrlUploadParams(S3UrlUploadParams):
    enable_generator_detection: bool = Field(
        False,
        description="Whether to include prediction for the source of the deepfake (generator model)",
    )


class ProcessItem(BaseModel):
    """Individual process in the list"""

    pid: int = Field(..., description="Unique ID for the processing job")
    cid: int | None = Field(None, description="Client ID that requested the processing")
    name: str | None = Field(None, description="Label of the processing job (Client defined)")
    status: int | None = Field(
        None,
        description="Shows the processing state of the job. Status is 0: pending, 1: processing, 2: completed, -1:failed, -2 aborted",
    )
    statusmsg: str | None = Field(None, description="Reason for success or failure")
    duration: float | None = Field(None, description="duration of the audio signal (in sec)")
    datetime: datetime_aliased | None = Field(
        None,
        description="date and time the request for processing was inserted into the system",
    )
    completed_at: datetime_aliased | None = Field(
        None, description="date and time the batch job completed"
    )
    processing_seconds: float | None = Field(
        None,
        description="Seconds the server spent processing the batch job, without upload, queueing and polling. Set on completed batch jobs.",
    )
    meta: str | None = Field(None, description="A JSON string containing additional metadata")

    @property
    def is_completed(self) -> bool:
        return self.status == ProcessStatus.COMPLETED

    @property
    def is_processing(self) -> bool:
        return self.status == ProcessStatus.PROCESSING

    @property
    def is_failed(self) -> bool:
        return self.status == ProcessStatus.FAILED

    @property
    def is_pending(self) -> bool:
        return self.status == ProcessStatus.PENDING


class ProcessListParams(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    page: int = Field(0, ge=0, description="Page number for pagination.")
    page_size: int = Field(
        1000, ge=1, le=1000, description="Number of processes per page.", alias="pageSize"
    )
    sort: Literal["asc", "desc"] = "asc"
    start_date: date | None = Field(
        None,
        alias="startDate",
        description="Filter processes created on or after this date (YYYY-MM-DD)",
    )
    end_date: date | None = Field(
        None,
        alias="endDate",
        description="Filter processes created before this date (YYYY-MM-DD)",
    )


class ProcessListResponse(BaseModel):
    """Response from list processes endpoint"""

    processes: list[ProcessItem]

    def __iter__(self):
        """Iterates over the processes, so the response can be used like a list."""
        return iter(self.processes)

    def __len__(self) -> int:
        return len(self.processes)

    def __getitem__(self, index):
        return self.processes[index]

    @computed_field  # type: ignore[prop-decorator]
    @property
    def total_count(self) -> int:
        return len(self.processes)

    def completed_processes(self) -> list[ProcessItem]:
        return [p for p in self.processes if p.is_completed]

    def processing_processes(self) -> list[ProcessItem]:
        return [p for p in self.processes if p.is_processing]

    def failed_processes(self) -> list[ProcessItem]:
        return [p for p in self.processes if p.is_failed]


class _SerializableModel(BaseModel):
    """Base for result models that omits null fields on serialization by default."""

    def model_dump(self, **kwargs):
        kwargs.setdefault("exclude_none", True)
        return super().model_dump(**kwargs)

    def model_dump_json(self, **kwargs):
        kwargs.setdefault("exclude_none", True)
        return super().model_dump_json(**kwargs)


class ModelPredictions(_SerializableModel):
    label: str | None = Field(None, description="The name of the class", examples=["happy"])
    posterior: str | None = Field(
        None,
        description="The probability of this class, as a string. The posteriors of one result add up to about 1, except for language, which lists only the top 3 languages. For diarization there is one per speaker of the recording, highest first. Use float(posterior) as a score when finalLabel is not enough",
        examples=["0.754"],
    )
    score: str | None = Field(
        None,
        description="The regression score for continuous tasks (e.g. intensity), bounded in (0,1); in [-1, 1] for continuous_valence and continuous_arousal",
        examples=["0.62"],
    )
    dominantInSegments: list[int] | None = Field(
        None, description="Internal field, usually empty. You can ignore it."
    )


class OverlapSegment(_SerializableModel):
    startTime: str | None = Field(
        None, description="The start time of the interval in seconds", examples=["5.640"]
    )
    endTime: str | None = Field(
        None, description="The end time of the interval in seconds", examples=["6.180"]
    )
    speakers: list[str] | None = Field(
        None,
        description="The speakers active in the interval",
        examples=[["SPEAKER_00", "SPEAKER_01"]],
    )


class ResultItem(_SerializableModel):
    id: str | None = Field(None, description="The id of the segment/utterance", examples=["1"])
    startTime: str | None = Field(
        None, description="The start time of the segment/utterance in seconds", examples=["0.209"]
    )
    endTime: str | None = Field(
        None, description="The end time of the segment/utterance in seconds", examples=["7.681"]
    )
    task: str | None = Field(
        None,
        description="The task. Behavioral: emotion, strength, positivity, speaking_rate, hesitation, engagement, intensity. Speaking style: whispering, shouting, breathiness, monotony, fluency. Speaker: gender, age. Signal quality: signal_quality.snr, signal_quality.c50, signal_quality.sdr, signal_quality.overall. Vocalization events (only when detected): laugh, sigh, cough, sneeze, scream. Other: diarization, asr, language, features, focus, continuous_valence, continuous_arousal. Deepfakes API: deepfake, visual_deepfake, generator. "
        "Consider visiting the guides at docs.behavioralsignals.com for the latest examples.",
        examples=["emotion"],
    )
    prediction: list[ModelPredictions] | None = None
    finalLabel: str | None = Field(
        None,
        description="The label the API picks for this task. For behavioral tasks it is the label with the highest posterior. For diarization it is the speaker; it can differ from the top posterior when that speaker is talking over the segment. For focus it is suspected_<label>.",
        examples=["happy"],
    )
    level: str | None = Field(
        None,
        description="'utterance' in batch results. Streaming can also return 'segment'.",
        examples=["utterance"],
    )
    embedding: str | None = Field(
        None,
        description="The embedding as a stringified array: the speaker embedding (192 values) on the diarization row of a speaker's first utterance, or the behavioral embedding (768 values) on the features row.",
        examples=["[11.614513397216797, -15.228992462158203, -4.92175817489624, ...]"],
    )
    overlapDuration: str | None = Field(
        None,
        description="Diarization only, present when the segment has overlapping speech: total seconds where two or more speakers talk at once.",
        examples=["0.540"],
    )
    overlapRatio: str | None = Field(
        None,
        description="Diarization only, present when the segment has overlapping speech: overlapDuration divided by the segment duration.",
        examples=["0.088"],
    )
    overlapSegments: list[OverlapSegment] | None = Field(
        None,
        description="Diarization only, present when the segment has overlapping speech: the intervals where two or more speakers talk at once, with all speakers active in each.",
    )

    @computed_field  # type: ignore[prop-decorator]
    @property
    def st(self) -> float | None:
        return float(self.startTime) if self.startTime else None

    @computed_field  # type: ignore[prop-decorator]
    @property
    def et(self) -> float | None:
        return float(self.endTime) if self.endTime else None


class ResultResponse(_SerializableModel):
    pid: int | None = Field(None, description="Unique ID for the processing job")
    cid: int | None = Field(None, description="Client ID that requested the processing")
    code: int | None = Field(None, description="Code indicating status")
    message: str | None = Field(None, description="Description of status")
    modelVersion: str | None = Field(None, description="Version of the models used for inference")
    results: list[ResultItem] | None = None


class VideoResultResponse(_SerializableModel):
    """Result of a video deepfake detection process.

    Unlike the audio result response, a video process returns two separate result
    lists: one for the deepfake detection performed on the audio track and one for
    the deepfake detection performed on the video frames.
    """

    pid: int | None = Field(None, description="Unique ID for the processing job")
    cid: int | None = Field(None, description="Client ID that requested the processing")
    code: int | None = Field(None, description="Code indicating status")
    message: str | None = Field(None, description="Description of status")
    modelVersion: str | None = Field(None, description="Version of the models used for inference")
    audio_results: list[ResultItem] | None = Field(
        None, description="Audio deepfake detection results"
    )
    video_results: list[ResultItem] | None = Field(
        None, description="Video deepfake detection results"
    )


class StreamingResultResponse(_SerializableModel):
    pid: int | None = Field(None, description="Unique ID for the processing job")
    cid: int | None = Field(None, description="Client ID that requested the processing")
    message_id: int | None = Field(
        None, alias="messageId", description="Incremental message ID for the stream"
    )
    results: list[ResultItem] | None = Field(
        None, alias="result", description="List of result items"
    )

    @field_validator("results", mode="before")
    @classmethod
    def _drop_empty_strings(cls, results: Any) -> Any:
        # The gRPC message has every unset string as "" (e.g. the label and posterior of a score);
        # drop them, so streaming results look like batch ones
        return _without_empty_strings(results)


def _without_empty_strings(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _without_empty_strings(item) for key, item in value.items() if item != ""}
    if isinstance(value, list):
        return [_without_empty_strings(item) for item in value]
    return value
