import gc
import socket
import threading
import contextlib
from concurrent import futures

import grpc
import pytest

from behavioralsignals import END_OF_TURN, StreamingOptions, base
from behavioralsignals.base import BaseClient, StreamingResults
from behavioralsignals.deepfakes import Deepfakes
from behavioralsignals.generated import api_pb2 as pb
from behavioralsignals.generated import api_pb2_grpc as pb_grpc
from behavioralsignals.behavioral import Behavioral
from behavioralsignals.configuration import Configuration


RPC_PATH = "/behavioral_api.grpc.v1.BehavioralStreamingApi/"


class FakeChannel:
    """Stands in for a gRPC channel: records the call and replays canned responses."""

    def __init__(self, responses):
        self.responses = responses
        self.path = None
        self.sent = []

    def stream_stream(self, path, **kwargs):
        def call(messages):
            self.path = path
            self.sent.extend(messages)
            return iter(self.responses)

        return call

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return False


def fake_channel(monkeypatch, responses=()):
    """Replaces the gRPC channel. Returns the channel that recorded the call."""
    channel = FakeChannel(responses)
    monkeypatch.setattr(BaseClient, "_get_channel_context", lambda self: channel)
    return channel


def make_client(cls):
    """Client without network: only the configuration the streaming call needs."""
    client = cls.__new__(cls)
    client.config = Configuration(cid="123", api_key="secret")
    return client


def stream_audio(cls, level="utterance", audio=(b"aa", b"bb")):
    options = StreamingOptions(encoding="LINEAR_PCM", sample_rate=8000, level=level)
    return list(make_client(cls).stream_audio(audio_stream=iter(audio), options=options))


@pytest.mark.parametrize(
    ("cls", "rpc"), [(Behavioral, "StreamAudio"), (Deepfakes, "DeepfakeDetection")]
)
def test_stream_audio_calls_its_own_rpc(monkeypatch, cls, rpc):
    channel = fake_channel(monkeypatch)
    stream_audio(cls)
    assert channel.path == RPC_PATH + rpc


@pytest.mark.parametrize("cls", [Behavioral, Deepfakes])
def test_stream_audio_sends_the_config_first_then_the_chunks(monkeypatch, cls):
    channel = fake_channel(monkeypatch)
    stream_audio(cls)
    config, *chunks = channel.sent
    assert config.config.sample_rate_hertz == 8000
    assert config.config.encoding == pb.AudioEncoding.LINEAR_PCM
    assert config.config.level == pb.Level.utterance
    assert config.audio_content == b""
    assert [message.audio_content for message in chunks] == [b"aa", b"bb"]
    assert not any(message.end_of_turn for message in channel.sent)


@pytest.mark.parametrize("cls", [Behavioral, Deepfakes])
def test_stream_audio_sends_end_of_turn_as_its_own_message(monkeypatch, cls):
    channel = fake_channel(monkeypatch)
    stream_audio(cls, audio=(b"aa", END_OF_TURN, b"bb"))
    _, first, marker, last = channel.sent
    assert [first.audio_content, last.audio_content] == [b"aa", b"bb"]
    assert not first.end_of_turn and not last.end_of_turn
    assert marker.end_of_turn
    assert marker.audio_content == b""
    assert not marker.HasField("config")
    assert (marker.cid, marker.x_auth_token) == (123, "secret")


def test_stream_audio_sends_the_credentials_on_every_message(monkeypatch):
    channel = fake_channel(monkeypatch)
    stream_audio(Behavioral)
    assert {(message.cid, message.x_auth_token) for message in channel.sent} == {(123, "secret")}


def test_streaming_level_all_asks_for_both_levels(monkeypatch):
    channel = fake_channel(monkeypatch)
    stream_audio(Behavioral, level="all")
    assert not channel.sent[0].config.HasField("level")


def test_streaming_sends_focus_only_when_asked():
    assert not StreamingOptions(encoding="LINEAR_PCM").to_pb_config().HasField("focus")
    config = StreamingOptions(
        encoding="LINEAR_PCM", focus=["angry", "low_confidence"], sensitivity="high"
    ).to_pb_config()
    assert list(config.focus.labels) == ["angry", "low_confidence"]
    assert config.focus.sensitivity == "high"


def test_streaming_sends_an_empty_focus_list_for_the_api_to_reject():
    config = StreamingOptions(encoding="LINEAR_PCM", focus=[]).to_pb_config()
    assert config.HasField("focus") and list(config.focus.labels) == []


def test_streaming_sends_feature_embedding_only_when_asked():
    assert not StreamingOptions(encoding="LINEAR_PCM").to_pb_config().HasField("feature_embedding")
    config = StreamingOptions(encoding="LINEAR_PCM", embeddings=True).to_pb_config()
    assert config.feature_embedding


def test_streaming_sends_continuous_only_when_asked():
    assert list(StreamingOptions(encoding="LINEAR_PCM").to_pb_config().continuous) == []
    config = StreamingOptions(
        encoding="LINEAR_PCM", continuous=["valence", "arousal"]
    ).to_pb_config()
    assert list(config.continuous) == ["valence", "arousal"]


@pytest.mark.parametrize("cls", [Behavioral, Deepfakes])
def test_stream_audio_parses_the_responses(monkeypatch, cls):
    response = pb.StreamResult(
        cid=123,
        pid=7,
        message_id=2,
        result=[
            pb.InferenceResult(
                id="1",
                start_time="0.487",
                end_time="3.001",
                task="emotion",
                final_label="sad",
                prediction=[pb.Prediction(label="sad", posterior="0.9")],
            )
        ],
    )
    fake_channel(monkeypatch, [response])
    results = stream_audio(cls)
    assert [(result.pid, result.message_id) for result in results] == [(7, 2)]
    item = results[0].results[0]
    assert (item.st, item.et, item.task, item.finalLabel) == (0.487, 3.001, "emotion", "sad")
    assert [(p.label, p.posterior) for p in item.prediction] == [("sad", "0.9")]


def test_stream_audio_drops_the_empty_fields_of_a_score(monkeypatch):
    response = pb.StreamResult(
        pid=7,
        result=[
            pb.InferenceResult(
                id="2",
                start_time="0.00",
                end_time="2.00",
                task="intensity",
                level=pb.Level.Value("segment"),
                prediction=[pb.Prediction(score="0.3231", posterior="")],
            )
        ],
    )
    fake_channel(monkeypatch, [response])
    item = stream_audio(Behavioral)[0].results[0]
    assert item.model_dump(exclude={"st", "et"}) == {
        "id": "2",
        "startTime": "0.00",
        "endTime": "2.00",
        "task": "intensity",
        "prediction": [{"score": "0.3231"}],
        "level": "segment",
    }


def test_stream_audio_parses_diarization_posteriors_and_overlap(monkeypatch):
    response = pb.StreamResult(
        pid=7,
        result=[
            pb.InferenceResult(
                id="3",
                start_time="43.703",
                end_time="46.319",
                task="diarization",
                final_label="SPEAKER_03",
                prediction=[
                    pb.Prediction(label="SPEAKER_03", posterior="0.798"),
                    pb.Prediction(label="SPEAKER_02", posterior="0.202"),
                ],
                overlap_duration="0.253",
                overlap_ratio="0.097",
                overlap_segments=[
                    pb.OverlapSegment(
                        start_time="45.695",
                        end_time="45.948",
                        speakers=["SPEAKER_02", "SPEAKER_03"],
                    )
                ],
            )
        ],
    )
    fake_channel(monkeypatch, [response])
    item = stream_audio(Behavioral)[0].results[0]
    assert [(p.label, p.posterior) for p in item.prediction] == [
        ("SPEAKER_03", "0.798"),
        ("SPEAKER_02", "0.202"),
    ]
    assert (item.overlapDuration, item.overlapRatio) == ("0.253", "0.097")
    assert [(o.startTime, o.endTime, o.speakers) for o in item.overlapSegments] == [
        ("45.695", "45.948", ["SPEAKER_02", "SPEAKER_03"])
    ]


class HangingStreamingApi(pb_grpc.BehavioralStreamingApiServicer):
    """Answers once, then holds the stream open without answering again."""

    def __init__(self):
        self.stop = threading.Event()
        # Set when the stream ends on the server, e.g. because the client closed it
        self.ended = threading.Event()
        self.config = None

    def StreamAudio(self, request_iterator, context):
        context.add_callback(self.ended.set)
        next(request_iterator)
        yield pb.StreamResult(pid=1)
        self.stop.wait()

    DeepfakeDetection = StreamAudio


def start_silent_proxy(target_port, silent):
    """Forwards TCP to the target port until `silent` is set, then drops all bytes and keeps
    the connection open, like a network that went down without closing it. Returns the port and
    the sockets to close."""
    listener = socket.create_server(("localhost", 0))
    sockets = [listener]

    def pump(source, sink):
        while data := source.recv(65536):
            if not silent.is_set():
                sink.sendall(data)

    def accept():
        client, _ = listener.accept()
        server = socket.create_connection(("localhost", target_port))
        sockets.extend((client, server))
        for source, sink in ((client, server), (server, client)):
            threading.Thread(target=pump, args=(source, sink), daemon=True).start()

    threading.Thread(target=accept, daemon=True).start()
    return listener.getsockname()[1], sockets


def test_stream_audio_fails_when_the_network_drops_silently(monkeypatch):
    monkeypatch.setattr(base, "KEEPALIVE_TIME_MS", 1000)
    monkeypatch.setattr(base, "KEEPALIVE_TIMEOUT_MS", 1000)
    api = HangingStreamingApi()
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=2))
    pb_grpc.add_BehavioralStreamingApiServicer_to_server(api, server)
    silent = threading.Event()
    proxy_port, sockets = start_silent_proxy(server.add_insecure_port("localhost:0"), silent)
    server.start()
    client = make_client(Behavioral)
    client.config = Configuration(
        cid="123", api_key="secret", streaming_api_url=f"localhost:{proxy_port}", use_ssl=False
    )
    options = StreamingOptions(encoding="LINEAR_PCM", sample_rate=8000)
    errors = []

    def consume():
        responses = client.stream_audio(audio_stream=iter([b"aa"]), options=options)
        next(responses)
        silent.set()
        try:
            next(responses)
        except grpc.RpcError as error:
            errors.append(error.code())

    consumer = threading.Thread(target=consume, daemon=True)
    consumer.start()
    consumer.join(timeout=15)
    api.stop.set()
    server.stop(grace=None)
    for open_socket in sockets:
        open_socket.close()
    assert errors == [grpc.StatusCode.UNAVAILABLE]


def test_an_idle_stream_stays_open_on_a_grpc_server_with_default_settings(monkeypatch):
    # A default server allows one ping every 5 minutes while no data flows, and closes the
    # connection after a few more
    monkeypatch.setattr(base, "KEEPALIVE_TIME_MS", 500)
    api = HangingStreamingApi()
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=2))
    pb_grpc.add_BehavioralStreamingApiServicer_to_server(api, server)
    port = server.add_insecure_port("localhost:0")
    server.start()
    client = make_client(Behavioral)
    client.config = Configuration(
        cid="123", api_key="secret", streaming_api_url=f"localhost:{port}", use_ssl=False
    )
    options = StreamingOptions(encoding="LINEAR_PCM", sample_rate=8000)
    errors = []

    def consume():
        responses = client.stream_audio(audio_stream=iter([b"aa"]), options=options)
        try:
            list(responses)
        except grpc.RpcError as error:
            errors.append(error.code())

    consumer = threading.Thread(target=consume, daemon=True)
    consumer.start()
    consumer.join(timeout=4)
    errors_while_idle = list(errors)
    api.stop.set()
    server.stop(grace=None)
    assert errors_while_idle == []


def test_the_tls_channel_uses_keepalive(monkeypatch):
    calls = []
    monkeypatch.setattr(grpc, "secure_channel", lambda *args, **kwargs: calls.append(kwargs))
    make_client(Behavioral)._get_channel_context()
    assert ("grpc.keepalive_time_ms", base.KEEPALIVE_TIME_MS) in calls[0]["options"]


@pytest.fixture
def hanging_api():
    """A local streaming API that never ends a stream, with the configuration that uses it."""
    api = HangingStreamingApi()
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=2))
    pb_grpc.add_BehavioralStreamingApiServicer_to_server(api, server)
    port = server.add_insecure_port("localhost:0")
    server.start()
    api.config = Configuration(
        cid="123", api_key="secret", streaming_api_url=f"localhost:{port}", use_ssl=False
    )
    yield api
    api.stop.set()
    server.stop(grace=None)


@pytest.mark.parametrize("cls", [Behavioral, Deepfakes])
def test_cancel_ends_a_stream_that_waits_for_results(hanging_api, cls):
    client = make_client(cls)
    client.config = hanging_api.config
    options = StreamingOptions(encoding="LINEAR_PCM", sample_rate=8000)
    responses = client.stream_audio(audio_stream=iter([b"aa"]), options=options)
    read = []

    def consume():
        read.extend(responses)

    next(responses)
    consumer = threading.Thread(target=consume, daemon=True)
    consumer.start()
    responses.cancel()
    consumer.join(timeout=5)
    assert not consumer.is_alive()
    assert read == []


def test_cancel_before_reading_opens_no_stream(monkeypatch):
    channel = fake_channel(monkeypatch)
    options = StreamingOptions(encoding="LINEAR_PCM", sample_rate=8000)
    responses = make_client(Behavioral).stream_audio(audio_stream=iter([b"aa"]), options=options)
    responses.cancel()
    assert list(responses) == []
    assert channel.path is None


class FakeRpcError(grpc.RpcError):
    pass


def test_stream_audio_raises_the_errors_of_the_api(monkeypatch):
    def failing_responses():
        raise FakeRpcError()
        yield

    fake_channel(monkeypatch, failing_responses())
    with pytest.raises(FakeRpcError):
        stream_audio(Behavioral)


def test_leaving_the_loop_early_ends_the_stream(hanging_api):
    client = make_client(Behavioral)
    client.config = hanging_api.config
    options = StreamingOptions(encoding="LINEAR_PCM", sample_rate=8000)
    gc.disable()  # the stream must end without waiting for the garbage collector
    try:
        for _ in client.stream_audio(audio_stream=iter([b"aa"]), options=options):
            break
        assert hanging_api.ended.wait(timeout=5)
    finally:
        gc.enable()


def test_close_ends_the_stream(hanging_api):
    client = make_client(Behavioral)
    client.config = hanging_api.config
    options = StreamingOptions(encoding="LINEAR_PCM", sample_rate=8000)
    responses = client.stream_audio(audio_stream=iter([b"aa"]), options=options)
    next(responses)
    responses.close()
    assert hanging_api.ended.wait(timeout=5)
    assert list(responses) == []


class FakeCall:
    """Stands in for a gRPC call: fails once cancelled, as a real one does."""

    def __init__(self):
        self.cancelled = False

    def cancel(self):
        self.cancelled = True

    def __iter__(self):
        if self.cancelled:
            raise FakeRpcError()
        yield pb.StreamResult(pid=1)


def test_cancel_while_the_stream_starts_ends_the_loop():
    call = FakeCall()

    def start_call(channel):
        results.cancel()
        return call

    results = StreamingResults(contextlib.nullcontext, start_call)
    assert list(results) == []
    assert call.cancelled
