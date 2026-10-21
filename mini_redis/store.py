"""Mini Redis 핵심 스토리지 엔진.

자체 구현한 세 가지 기본 자료구조를 유기적으로 조합하여
O(1) 해시 검색, O(1) LRU 메모리 관리, O(log n) TTL 만료 시간 제어를 수행합니다.

- HashMap: Key -> RedisEntry 매핑 (내장 dict/set/collections 대체)
- DoublyLinkedList: 최근 사용 순서(LRU) 유지 (front: 최근 사용, back: 가장 오래됨)
- MinHeap: (expire_at, key, version) 최소 힙으로 만료 시각 추적
"""

import time
from typing import Callable, List, Optional, Union

from datastructures.doubly_linked_list import DoublyLinkedList
from datastructures.hash_map import HashMap
from datastructures.min_heap import MinHeap
from mini_redis.entry import RedisEntry
from mini_redis.parser import tokenize
from mini_redis.pubsub import PubSubBroker, Subscriber


class MiniRedisStore:
    """Mini Redis 커맨드 실행 및 상태 관리 엔진."""

    def __init__(self, now_func: Optional[Callable[[], float]] = None):
        self._map: HashMap = HashMap()
        self._lru: DoublyLinkedList = DoublyLinkedList()
        self._expire_heap: MinHeap = MinHeap()
        self._pubsub: PubSubBroker = PubSubBroker()

        self.used_memory: int = 0
        self.maxmemory: int = 0
        self.evicted_keys: int = 0
        self._now: Callable[[], float] = now_func if now_func is not None else time.time

    # ---------------- 메모리 및 엔트리 관리 ----------------

    def _entry_memory(self, key: str, value: str) -> int:
        """단일 키-값 쌍의 메모리 크기 계산 (UTF-8 바이트 길이 합계).

        공식: used_memory = Σ( len(utf8(key)) + len(utf8(value)) )
        """
        return len(key.encode("utf-8")) + len(value.encode("utf-8"))

    def _delete_entry(self, key: str, count_eviction: bool = False) -> bool:
        """키에 해당하는 엔트리를 맵, LRU 리스트, 메모리에서 일괄 제거합니다."""
        entry: Optional[RedisEntry] = self._map.remove(key)
        if entry is None:
            return False

        # LRU 리스트에서 O(1) 노드 제거
        self._lru.remove_node(entry.lru_node)

        # 힙에 남아있는 stale 엔트리 무효화를 위해 버전 증가
        entry.expire_version += 1

        # 메모리 사용량 차감
        self.used_memory -= self._entry_memory(entry.key, entry.value)

        if count_eviction:
            self.evicted_keys += 1

        return True

    # ---------------- 만료(TTL) 처리 ----------------

    def _expire_key_if_needed(self, key: str) -> bool:
        """특정 키의 만료 여부를 확인하고, 만료되었으면 즉시 삭제합니다.

        만료되어 삭제된 경우 True, 아니면 False를 반환합니다.
        """
        entry: Optional[RedisEntry] = self._map.get(key)
        if entry is None:
            return False

        if entry.expire_at is not None and entry.expire_at <= self._now():
            self._delete_entry(key)
            return True

        return False

    def _sweep_expired(self) -> None:
        """최소 힙의 루트를 확인하여 현재 시각 기준으로 만료된 키들을 능동적으로 정리합니다."""
        now = self._now()
        while not self._expire_heap.is_empty():
            top = self._expire_heap.peek()
            if top is None or top[0] > now:
                break

            expire_at, key, version = self._expire_heap.pop()
            entry: Optional[RedisEntry] = self._map.get(key)
            # 버전과 만료 시간이 정확히 일치할 때만 삭제 (SET 등으로 덮어써진 stale 아이템 무시)
            if entry is not None and entry.expire_version == version and entry.expire_at == expire_at:
                self._delete_entry(key)

    # ---------------- LRU 메모리 초과 방출 ----------------

    def _evict_lru_until_fit(self) -> None:
        """maxmemory > 0이고 used_memory가 한도를 초과하는 동안 LRU 키부터 제거합니다."""
        while self.maxmemory > 0 and self.used_memory > self.maxmemory:
            tail_node = self._lru.back_node()
            if tail_node is None:
                break
            victim_key: str = tail_node.data
            self._delete_entry(victim_key, count_eviction=True)

    # ---------------- String 타입 기본 명령어 (6개) ----------------

    def cmd_set(self, key: str, value: str) -> str:
        """SET key value: 키에 값을 저장합니다."""
        self._sweep_expired()
        self._expire_key_if_needed(key)

        new_size = self._entry_memory(key, value)
        # 단일 엔트리 자체가 maxmemory를 초과하는 경우: 저장하지 않고 에러 반환
        if self.maxmemory > 0 and new_size > self.maxmemory:
            return "(error) OOM command not allowed when used_memory > 'maxmemory'"

        existing: Optional[RedisEntry] = self._map.get(key)
        if existing is not None:
            # 기존 키를 덮어쓰는 경우: 기존 TTL은 초기화(삭제)한다
            old_size = self._entry_memory(existing.key, existing.value)
            self.used_memory -= old_size
            existing.value = value
            existing.expire_at = None
            existing.expire_version += 1
            self.used_memory += new_size
            self._lru.move_to_front(existing.lru_node)
        else:
            # 신규 키 삽입
            lru_node = self._lru.insert_front(key)
            entry = RedisEntry(key, value, lru_node)
            self._map.put(key, entry)
            self.used_memory += new_size

        self._evict_lru_until_fit()
        return "OK"

    def cmd_get(self, key: str) -> str:
        """GET key: 키의 값을 조회합니다."""
        self._sweep_expired()
        if self._expire_key_if_needed(key):
            return "(nil)"

        entry: Optional[RedisEntry] = self._map.get(key)
        if entry is None:
            return "(nil)"

        # 반환이 성공한 경우에만 LRU를 갱신한다
        self._lru.move_to_front(entry.lru_node)
        return f'"{entry.value}"'

    def cmd_del(self, key: str) -> str:
        """DEL key: 키를 삭제합니다."""
        self._sweep_expired()
        self._expire_key_if_needed(key)

        if self._delete_entry(key):
            return "(integer) 1"
        return "(integer) 0"

    def cmd_exists(self, key: str) -> str:
        """EXISTS key: 키 존재 여부를 확인합니다."""
        self._sweep_expired()
        self._expire_key_if_needed(key)

        if self._map.contains(key):
            return "(integer) 1"
        return "(integer) 0"

    def cmd_dbsize(self) -> str:
        """DBSIZE: 전체 유효 키 개수를 반환합니다."""
        self._sweep_expired()
        return f"(integer) {self._map.size()}"

    def cmd_keys(self) -> str:
        """KEYS: 전체 키 목록을 출력합니다."""
        self._sweep_expired()
        raw_keys = self._map.keys()
        live_keys = []
        for k in raw_keys:
            if not self._expire_key_if_needed(k):
                live_keys.append(k)

        if not live_keys:
            return "(empty array)"

        lines = [f'{i}. "{k}"' for i, k in enumerate(live_keys, start=1)]
        return "\n".join(lines)

    # ---------------- 메모리 관리 명령어 (2개) ----------------

    def cmd_config_set_maxmemory(self, bytes_str: str) -> str:
        """CONFIG SET maxmemory bytes: 최대 메모리 제한(바이트)을 설정합니다."""
        try:
            val = int(bytes_str)
        except ValueError:
            return "(error) ERR value is not an integer or out of range"

        if val < 0:
            return "(error) ERR value is not an integer or out of range"

        self.maxmemory = val
        self._evict_lru_until_fit()
        return "OK"

    def cmd_info_memory(self) -> str:
        """INFO memory: 현재 메모리 사용량, 최대 제한, 방출된 키 개수를 출력합니다."""
        self._sweep_expired()
        return (
            f"used_memory:{self.used_memory}\n"
            f"maxmemory:{self.maxmemory}\n"
            f"evicted_keys:{self.evicted_keys}"
        )

    # ---------------- TTL 관리 명령어 (2개) ----------------

    def cmd_expire(self, key: str, seconds_str: str) -> str:
        """EXPIRE key seconds: 키의 만료 시간을 설정합니다."""
        self._sweep_expired()
        if self._expire_key_if_needed(key):
            return "(integer) 0"

        entry: Optional[RedisEntry] = self._map.get(key)
        if entry is None:
            return "(integer) 0"

        try:
            seconds = int(seconds_str)
        except ValueError:
            return "(error) ERR value is not an integer or out of range"

        # seconds가 0 이하라면 즉시 만료 처리
        if seconds <= 0:
            self._delete_entry(key)
            return "(integer) 1"

        entry.expire_version += 1
        entry.expire_at = self._now() + seconds
        self._expire_heap.push((entry.expire_at, key, entry.expire_version))
        return "(integer) 1"

    def cmd_ttl(self, key: str) -> str:
        """TTL key: 키의 남은 만료 시간(초)을 조회합니다."""
        self._sweep_expired()
        if self._expire_key_if_needed(key):
            return "(integer) -2"

        entry: Optional[RedisEntry] = self._map.get(key)
        if entry is None:
            return "(integer) -2"

        if entry.expire_at is None:
            return "(integer) -1"

        remaining = entry.expire_at - self._now()
        rem_sec = int(remaining)
        if rem_sec < 0:
            self._delete_entry(key)
            return "(integer) -2"

        return f"(integer) {rem_sec}"

    # ---------------- Pub/Sub (보너스 과제 5) ----------------

    def cmd_publish(self, channel: str, message: str) -> str:
        """PUBLISH channel message: 채널로 메시지를 발행합니다."""
        count = self._pubsub.publish(channel, message)
        return f"(integer) {count}"

    def cmd_subscribe(self, channel: str, client_id: str = "cli-client") -> str:
        """SUBSCRIBE channel [client_id]: 채널을 구독합니다."""
        sub = Subscriber(client_id)
        count = self._pubsub.subscribe(channel, sub)
        return f"1) \"subscribe\"\n2) \"{channel}\"\n3) (integer) {count}"

    # ---------------- 명령 디스패처 ----------------

    def execute(self, command_line: Union[str, List[str]]) -> Optional[str]:
        """입력 문자열 또는 토큰 리스트를 파싱하고 적절한 명령을 실행합니다."""
        if isinstance(command_line, str):
            try:
                tokens = tokenize(command_line)
            except ValueError as exc:
                return f"(error) {exc}"
        else:
            tokens = command_line

        if not tokens:
            return None

        cmd_raw = tokens[0]
        cmd = cmd_raw.upper()
        args = tokens[1:]

        def arity_err() -> str:
            return f"(error) ERR wrong number of arguments for '{cmd}' command"

        # String Commands
        if cmd == "SET":
            if len(args) != 2:
                return arity_err()
            return self.cmd_set(args[0], args[1])

        if cmd == "GET":
            if len(args) != 1:
                return arity_err()
            return self.cmd_get(args[0])

        if cmd == "DEL":
            if len(args) != 1:
                return arity_err()
            return self.cmd_del(args[0])

        if cmd == "EXISTS":
            if len(args) != 1:
                return arity_err()
            return self.cmd_exists(args[0])

        if cmd == "DBSIZE":
            if len(args) != 0:
                return arity_err()
            return self.cmd_dbsize()

        if cmd == "KEYS":
            if len(args) != 0:
                return arity_err()
            return self.cmd_keys()

        # Memory Management Commands
        if cmd == "CONFIG":
            if len(args) != 3 or args[0].upper() != "SET" or args[1].lower() != "maxmemory":
                return arity_err()
            return self.cmd_config_set_maxmemory(args[2])

        if cmd == "INFO":
            if len(args) != 1 or args[0].lower() != "memory":
                return arity_err()
            return self.cmd_info_memory()

        # TTL Commands
        if cmd == "EXPIRE":
            if len(args) != 2:
                return arity_err()
            return self.cmd_expire(args[0], args[1])

        if cmd == "TTL":
            if len(args) != 1:
                return arity_err()
            return self.cmd_ttl(args[0])

        # Pub/Sub Bonus Commands
        if cmd == "PUBLISH":
            if len(args) != 2:
                return arity_err()
            return self.cmd_publish(args[0], args[1])

        if cmd == "SUBSCRIBE":
            if len(args) < 1 or len(args) > 2:
                return arity_err()
            client = args[1] if len(args) == 2 else "cli-client"
            return self.cmd_subscribe(args[0], client)

        return f"(error) ERR unknown command '{cmd_raw}'"
