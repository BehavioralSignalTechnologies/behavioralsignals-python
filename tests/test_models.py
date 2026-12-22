from datetime import datetime

import pytest

from behavioralsignals.models import ResultItem, ProcessItem, ProcessListResponse


def test_result_times_are_floats():
    item = ResultItem(task="emotion", startTime="0.209", endTime="7.681")
    assert (item.st, item.et) == pytest.approx((0.209, 7.681))
    assert item.model_dump()["st"] == pytest.approx(0.209)


def test_result_without_times_can_be_dumped():
    item = ResultItem(task="emotion")
    assert item.st is None and item.et is None
    assert item.model_dump() == {"task": "emotion"}


def test_result_with_empty_times_can_be_dumped():
    item = ResultItem(task="emotion", startTime="", endTime="")
    assert item.st is None and item.et is None
    assert item.model_dump() == {"task": "emotion", "startTime": "", "endTime": ""}


def test_process_list_can_be_used_like_a_list():
    response = ProcessListResponse(processes=[ProcessItem(pid=7), ProcessItem(pid=8)])
    assert [process.pid for process in response] == [7, 8]
    assert len(response) == 2
    assert response[0].pid == 7


def test_process_list_still_serializes_its_own_fields():
    response = ProcessListResponse(processes=[ProcessItem(pid=7)])
    dump = response.model_dump()
    assert dump["total_count"] == 1
    assert [process["pid"] for process in dump["processes"]] == [7]


def test_diarization_result_with_overlap():
    item = ResultItem.model_validate(
        {
            "task": "diarization",
            "finalLabel": "SPEAKER_00",
            "prediction": [
                {"label": "SPEAKER_00", "posterior": "0.84"},
                {"label": "SPEAKER_01", "posterior": "0.16"},
            ],
            "overlapDuration": "0.54",
            "overlapRatio": "0.088",
            "overlapSegments": [
                {"startTime": "5.64", "endTime": "6.18", "speakers": ["SPEAKER_00", "SPEAKER_01"]}
            ],
        }
    )
    assert item.overlapSegments[0].speakers == ["SPEAKER_00", "SPEAKER_01"]
    assert item.model_dump()["overlapSegments"] == [
        {"startTime": "5.64", "endTime": "6.18", "speakers": ["SPEAKER_00", "SPEAKER_01"]}
    ]


def test_diarization_result_without_overlap_has_no_overlap_fields():
    item = ResultItem.model_validate({"task": "diarization", "finalLabel": "SPEAKER_00"})
    assert not {"overlapDuration", "overlapRatio", "overlapSegments"} & set(item.model_dump())


def test_completed_process_has_its_processing_time():
    process = ProcessItem.model_validate(
        {
            "pid": 7,
            "status": 2,
            "processing_seconds": 12.5,
            "completed_at": "2026-01-05T10:00:03.5",
        }
    )
    assert isinstance(process.processing_seconds, float)
    assert process.processing_seconds == pytest.approx(12.5)
    assert process.completed_at == datetime(2026, 1, 5, 10, 0, 3, 500000)


def test_process_without_processing_time():
    process = ProcessItem.model_validate({"pid": 7})
    assert process.processing_seconds is None
    assert process.completed_at is None
