# Mini Redis CLI — a tiny store that finds information extremely fast

> **Field**: AI/SW Fundamentals | **Category**: Data Structures and Algorithms (80-hour mission)
> **Core principle**: No use whatsoever of Python's built-in `dict`, `set`, or `collections`!
> A CLI-based Mini Redis engine completed by implementing core data structures — a hash map, a doubly linked list, a min-heap, and more — entirely from scratch.

---

## 1. Project Overview

Redis is the most widely used in-memory key-value database in the world. Redis is extremely fast not simply because it loads data into memory, but because it organically combines a **hash map (HashMap)**, a **doubly linked list**, and a **min-heap** for their respective purposes, achieving $O(1)$ and $O(\log n)$ complexity.

This project implements its fundamental data structures from the ground up without relying on built-in collection libraries, faithfully reproducing an LRU (Least Recently Used) eviction policy and a heap-based TTL (Time-To-Live) expiration mechanism in a memory-constrained environment.

```mermaid
flowchart TD
    CLI["CLI REPL (mini-redis>)"] --> Parser["Command Parser (shlex / tokenizer)"]
    Parser --> Engine["MiniRedis Store Engine"]

    subgraph Storage["저장소 & 알고리즘 조합"]
        Engine -->|Key -> Entry Lookup| HM["HashMap (Separate Chaining)\n- DJB2 Hash Function\n- DoublyLinkedList Buckets\n- 0.75 Load Factor Resizing"]
        Engine -->|O(1) Access Order Tracking| DLL["Doubly Linked List (LRU)\n- Head (MRU) <-> Tail (LRU)\n- Sentinel Nodes for O(1) ops"]
        Engine -->|O(1) Peek / O(log n) Expiration| Heap["Min-Heap (TTL)\n- (expire_at, key, version)\n- Active & Lazy Deletion"]
    end

    subgraph MemoryMgr["메모리 & 수명 관리"]
        Engine -->|used_memory = Σ(len(k) + len(v))| Mem["Memory Tracker\n- CONFIG SET maxmemory\n- INFO memory"]
        Mem -->|used_memory > maxmemory| Evict["LRU Eviction (Tail Drop)"]
    end
```

---

## 2. The Four Assignment Goals and Detailed Technical Analysis

### ① The Hash Map's Hash Function and Collision Resolution (Chaining)
- **Hash function (DJB2)**:
  It iterates over each UTF-8 byte of the string, accumulating a multiple of 33 and applying 32-bit masking.
  $$h = ((h \ll 5) + h) + \text{byte}$$
  It distributes bits better than a simple division or summation approach, minimizing hash collisions.
- **Collision resolution (Separate Chaining)**:
  When a collision occurs where multiple keys map to the same bucket index, it is resolved by chaining `HashEntry(key, value)` nodes onto the `DoublyLinkedList` assigned to each bucket slot.
- **Dynamic resizing (Rehashing)**:
  When the load factor ($\alpha = \frac{\text{size}}{\text{capacity}}$) exceeds `0.75`, the bucket capacity is doubled and all existing entries are rehashed into the new bucket table, consistently maintaining an average lookup time of $O(1)$.

### ② Why the Doubly Linked List + Hash Map Combination Enables O(1) LRU Tracking
- In an ordinary list or array, finding a specific element and moving it to the front or deleting it requires $O(n)$ sequential search.
- In this Mini Redis, the hash map's value holds a `RedisEntry`, and this entry **directly points to a node (`Node`) reference in the LRU doubly linked list**.
- Therefore, on a `GET` or `SET` call:
  1. The `RedisEntry` is obtained in $O(1)$ via a hash map lookup.
  2. The corresponding node in the list is accessed instantly via the entry's stored `lru_node` reference, with no further search needed.
  3. Unlinking that node in the doubly linked list (which has sentinel nodes) and reattaching it right after the head (`move_to_front`) is performed in **pure $O(1)$**.
- When evicting memory, the node at the tail end of the list (`tail.prev`) is looked up to identify the key to evict (the LRU victim) in $O(1)$.

### ③ Why a Min-Heap Is Suited to Managing TTL Expiration Times
- Sequentially scanning the expiration time of every key every second ($O(n)$) causes a serious bottleneck as the amount of data grows.
- A `MinHeap` is a complete binary tree array structure that can **`peek` the root node holding the earliest expiration time (the minimum value) in $O(1)$ time**.
- If the top node hasn't expired yet, there's no need to even check the lower nodes that will expire later, dramatically reducing checking cost.
- On expiration, the root node is popped ($O(\log n)$), and a **lazy deletion strategy** that verifies whether `expire_version` and `expire_at` match is used in parallel to avoid unnecessary heap reconstruction.

### ④ The Full LRU Eviction Flow in a Memory-Constrained Environment
1. **Memory calculation formula**:
   $$\text{used\_memory} = \sum (\text{len}(\text{utf8}(\text{key})) + \text{len}(\text{utf8}(\text{value})))$$
   This maintains the pure sum of bytes, excluding data-structure node/pointer overhead.
2. **Single-entry check**:
   If the byte size of the (key + value) being newly stored alone exceeds `maxmemory`, the write is rejected and `(error) OOM command not allowed when used_memory > 'maxmemory'` is returned.
3. **Incremental update and eviction**:
   - When overwriting an existing key: the old size is subtracted, the new size is added, the TTL is reset, and the LRU position is refreshed.
   - When adding a new key: the new size is added and it is inserted at the LRU head.
   - While `used_memory > maxmemory`: the `tail.prev` of the LRU list (the key that has gone longest unreferenced) is popped, removed from both the hash map and the LRU list, its memory is reclaimed, and the `evicted_keys` counter is incremented by 1.

---

## 3. Supported Command Specification

| Category | Command | Description | Example Output Format |
|---|---|---|---|
| **String** | `SET key value` | Store a value for a key (refreshes LRU, resets TTL, triggers OOM eviction) | `OK` |
| | `GET key` | Retrieve a key's value (LRU updated only on success; `(nil)` if expired) | `"value"` or `(nil)` |
| | `DEL key` | Delete a key (removed from the Map, LRU, and TTL together) | `(integer) 1` or `(integer) 0` |
| | `EXISTS key` | Check whether a key exists | `(integer) 1` or `(integer) 0` |
| | `DBSIZE` | Return the total number of valid keys | `(integer) N` |
| | `KEYS` | Print the list of all valid keys | `1. "key1"\n2. "key2"` or `(empty array)` |
| **Memory** | `CONFIG SET maxmemory <bytes>` | Set the maximum memory in bytes (0 = unlimited) | `OK` |
| | `INFO memory` | View memory usage, limit, and eviction figures | `used_memory:X\nmaxmemory:Y\nevicted_keys:Z` |
| **TTL** | `EXPIRE key <seconds>` | Set a key's expiration time (`<=0` seconds expires immediately) | `(integer) 1` or `(integer) 0` |
| | `TTL key` | Get the remaining time to expiration in seconds (-2: none/expired, -1: permanent) | `(integer) N` |
| **Bonus** | `PUBLISH channel message` | Broadcast a message to a channel | `(integer) <number of receivers>` |
| | `SUBSCRIBE channel [id]` | Register a channel subscription | `1) "subscribe"\n...` |

---

## 4. Directory Structure

```
uptriangle/
├── .gitignore
├── README.md                   # 프로젝트 종합 설명서
├── STACK_QUEUE_DEQUE.md        # [보너스 2] 스택/큐/덱 심층 개념 분석 문서
├── main.py                     # CLI 진입점 스크립트
├── datastructures/             # 순수 자체 구현 자료구조 패키지
│   ├── __init__.py
│   ├── doubly_linked_list.py   # 이중 연결 리스트 (센티넬 노드, O(1) 이동)
│   ├── hash_map.py             # 체이닝 해시맵 (DJB2, 로드팩터 0.75 리사이즈)
│   ├── min_heap.py             # 최소 힙 (우선순위 큐, heapify up/down)
│   ├── dynamic_array.py        # [보너스 1] 동적 배열 (배열 2배 확장 및 축소)
│   ├── binary_tree.py          # [보너스 3] 이진 트리 (전위/중위/후위/레벨 순회)
│   └── binary_search_tree.py   # [보너스 4] 이진 탐색 트리 (BST 탐색/삭제/정렬)
├── mini_redis/                 # Mini Redis 엔진 & 인터페이스
│   ├── __init__.py
│   ├── entry.py                # 키 엔트리 데이터 클래스
│   ├── parser.py                # 따옴표/공백 처리 명령어 토크나이저
│   ├── pubsub.py                # [보너스 5] 채널 기반 Pub/Sub 브로커
│   ├── store.py                 # Mini Redis 핵심 저장소 및 명령어 실행기
│   └── cli.py                   # 대화형 REPL 인터페이스
└── tests/                      # 테스트 스위트 (100% 자체 통과)
    ├── __init__.py
    ├── test_doubly_linked_list.py
    ├── test_hash_map.py
    ├── test_min_heap.py
    ├── test_dynamic_array.py
    ├── test_binary_tree.py
    ├── test_bst.py
    ├── test_store.py
    ├── test_pubsub.py
    └── test_cli.py
```

---

## 5. How to Run and Test

### 5.1 Running the CLI
```bash
python3 main.py
```

Example session:
```
mini-redis> CONFIG SET maxmemory 30
OK
mini-redis> SET user:1 "Alice"
OK
mini-redis> SET user:2 "Bob"
OK
mini-redis> SET user:3 "Charlie"
OK
mini-redis> GET user:1
(nil)
mini-redis> INFO memory
used_memory:22
maxmemory:30
evicted_keys:1
mini-redis> KEYS
1. "user:2"
2. "user:3"
mini-redis> EXPIRE user:2 3
(integer) 1
mini-redis> TTL user:2
(integer) 3
mini-redis> exit
```

### 5.2 Running the Full Unit Test Suite
```bash
python3 -m unittest discover -s tests
```
Result:
```
..................................
----------------------------------------------------------------------
Ran 34 tests in 0.001s

OK
```
A total of 34 unit tests have been written, and they pass 100% for the data structures, OOM handling, LRU replacement, and expiration-time verification.
