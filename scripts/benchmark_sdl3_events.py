"""Compare native and Python decoding for common SDL3 input events.

Run from the repository root:
    python scripts/benchmark_sdl3_events.py
    python scripts/benchmark_sdl3_events.py --iterations 50000 --rounds 11
"""
from __future__ import annotations

import argparse
import json
import math
import platform
import statistics
import sys
import time
from pathlib import Path

import integrations.events
from backends import sdl3_events


def event_samples() -> dict[str, bytes]:
    events = {
        "window_resize": sdl3_events._Window(
            type=sdl3_events.SDL_EVENT_WINDOW_RESIZED,
            timestamp=123456,
            windowID=1,
            data1=1280,
            data2=720,
        ),
        "mouse_motion": sdl3_events._MouseMotion(
            type=sdl3_events.SDL_EVENT_MOUSE_MOTION,
            timestamp=123456,
            windowID=1,
            which=1,
            state=1,
            x=640.0,
            y=360.0,
            xrel=1.0,
            yrel=-1.0,
        ),
        "mouse_wheel": sdl3_events._MouseWheel(
            type=sdl3_events.SDL_EVENT_MOUSE_WHEEL,
            timestamp=123456,
            windowID=1,
            which=1,
            x=0.0,
            y=1.0,
            direction=0,
            mouse_x=640.0,
            mouse_y=360.0,
        ),
    }
    return {
        name: bytes(event).ljust(sdl3_events.SDL_EVENT_SIZE, b"\0")
        for name, event in events.items()
    }


def percentile(values: list[int], fraction: float) -> int:
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, math.ceil(fraction * len(ordered)) - 1))
    return ordered[index]


def measure(raw: bytes, *, native: bool, iterations: int, warmup: int, rounds: int) -> dict:
    sdl3_events._native_decode_sdl3_event = (
        _NATIVE_DECODER if native else None
    )
    decoder = sdl3_events.SDL3EventDecoder()
    for _ in range(warmup):
        decoder.decode(raw)
    samples = []
    for _ in range(rounds):
        started = time.perf_counter_ns()
        for _ in range(iterations):
            decoder.decode(raw)
        samples.append((time.perf_counter_ns() - started) // iterations)
    return {
        "median_ns_per_event": int(statistics.median(samples)),
        "p95_ns_per_event": percentile(samples, 0.95),
        "max_ns_per_event": max(samples),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iterations", type=int, default=20000)
    parser.add_argument("--warmup", type=int, default=2000)
    parser.add_argument("--rounds", type=int, default=9)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.iterations < 1 or args.warmup < 0 or args.rounds < 1:
        parser.error("iterations and rounds must be positive; warmup cannot be negative")
    return args


def main() -> int:
    global _NATIVE_DECODER
    args = parse_args()
    _NATIVE_DECODER = sdl3_events._native_decode_sdl3_event
    modes = ["python"] + (["rust"] if _NATIVE_DECODER is not None else [])
    original_decoder = sdl3_events._native_decode_sdl3_event
    try:
        cases = {}
        for event_name, raw in event_samples().items():
            timings = {
                mode: measure(
                    raw,
                    native=mode == "rust",
                    iterations=args.iterations,
                    warmup=args.warmup,
                    rounds=args.rounds,
                )
                for mode in modes
            }
            if "rust" in timings:
                timings["speedup"] = round(
                    timings["python"]["median_ns_per_event"]
                    / timings["rust"]["median_ns_per_event"],
                    3,
                )
            cases[event_name] = timings
    finally:
        sdl3_events._native_decode_sdl3_event = original_decoder

    result = {
        "benchmark": "yuktara-ui-sdl3-event-decoding",
        "schema_version": 1,
        "environment": {
            "python": sys.version,
            "platform": platform.platform(),
            "machine": platform.machine(),
            "processor": platform.processor(),
        },
        "iterations_per_round": args.iterations,
        "warmup_iterations": args.warmup,
        "rounds": args.rounds,
        "native_decoder_available": _NATIVE_DECODER is not None,
        "cases": cases,
        "notes": [
            "Measures decoding and normalized InputEvent construction only.",
            "SDL polling, runtime dispatch, rendering, and presentation are excluded.",
            "Compare runs on the same machine, Python build, and dependency set.",
        ],
    }
    payload = json.dumps(result, indent=2)
    print(payload)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload + "\n", encoding="utf-8")
        print(f"\nWrote benchmark results to {args.output}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    _NATIVE_DECODER = None
    raise SystemExit(main())
