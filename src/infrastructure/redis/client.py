from redis.client import Redis
from redis.exceptions import ResponseError
from redis.typing import EncodableT

from config.config import REDIS_GROUP, REDIS_STREAM, REDIS_URL


class RedisConnection:
    def __init__(self) -> None:
        self.client = Redis.from_url(REDIS_URL, decode_responses=True)

    def add_stream_event(self, data: dict, stream: str = REDIS_STREAM) -> str:
        message_id = self.client.xadd(stream, self._fields(data))
        self.client.expire(stream, 3600)
        return str(message_id)

    def read_stream_events(
        self,
        consumer: str,
        count: int = 10,
        block_ms: int = 2000,
        stream: str = REDIS_STREAM,
        group: str = REDIS_GROUP,
    ) -> list[dict]:
        self.ensure_consumer_group(stream, group)
        records = self.client.xreadgroup(
            group,
            consumer,
            {stream: ">"},
            count=count,
            block=block_ms,
        )
        events = []
        for stream_name, messages in self._stream_batches(records):
            for message_id, fields in self._message_pairs(messages):
                events.append({"id": message_id, "stream": stream_name, "fields": fields})
        return events

    def acknowledge_event(
        self,
        message_id: str,
        stream: str = REDIS_STREAM,
        group: str = REDIS_GROUP,
    ) -> int:
        return int(self.client.xack(stream, group, message_id))

    def claim_pending(
        self,
        consumer: str,
        min_idle_ms: int = 60_000,
        count: int = 10,
        stream: str = REDIS_STREAM,
        group: str = REDIS_GROUP,
    ) -> list[dict]:
        self.ensure_consumer_group(stream, group)
        claimed = self.client.xautoclaim(
            stream,
            group,
            consumer,
            min_idle_ms,
            start_id="0-0",
            count=count,
        )
        messages = claimed[1] if isinstance(claimed, (list, tuple)) and len(claimed) >= 2 else []
        return [
            {"id": message_id, "stream": stream, "fields": fields}
            for message_id, fields in self._message_pairs(messages)
        ]

    def _fields(self, data: dict) -> dict[EncodableT, EncodableT]:
        fields: dict[EncodableT, EncodableT] = {}
        for key, value in data.items():
            fields[str(key)] = "" if value is None else str(value)
        return fields

    def ensure_consumer_group(self, stream: str = REDIS_STREAM, group: str = REDIS_GROUP) -> None:
        try:
            self.client.xgroup_create(stream, group, id="$", mkstream=True)
        except ResponseError as exc:
            if "BUSYGROUP" not in str(exc):
                raise

    def _message_pairs(self, messages: object) -> list[tuple[str, dict[str, str]]]:
        if not isinstance(messages, (list, tuple)):
            return []
        pairs: list[tuple[str, dict[str, str]]] = []
        for item in messages:
            if not isinstance(item, (list, tuple)) or len(item) < 2 or not isinstance(item[1], dict):
                continue
            pairs.append((str(item[0]), {str(key): str(value) for key, value in item[1].items()}))
        return pairs

    def _stream_batches(self, records: object) -> list[tuple[str, object]]:
        if isinstance(records, dict):
            return [(str(name), messages) for name, messages in records.items()]
        if not isinstance(records, (list, tuple)):
            return []
        batches: list[tuple[str, object]] = []
        for item in records:
            if isinstance(item, (list, tuple)) and len(item) >= 2:
                batches.append((str(item[0]), item[1]))
        return batches
