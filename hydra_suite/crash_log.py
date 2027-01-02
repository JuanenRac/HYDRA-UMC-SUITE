# =============================================================================
# HYDRA-UMC SUITE - crash_log.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
#
# The packaged program has no console, so an error nothing caught leaves no trace. These hooks write it to a file
# next to the settings, without stopping anything else: the errors of the screen callbacks, of other threads and of
# the background tasks. Off with `error_log_enabled` = false in the configuration file. The file keeps one earlier
# copy when it grows past the limit.
# =============================================================================
from __future__ import annotations

import logging
import os
import sys
import threading
import time
import traceback
from pathlib import Path

logger = logging.getLogger(__name__)

MAX_BYTES = 1_000_000


def enabled(config: dict) -> bool:
    return config.get("error_log_enabled", True) is not False


def write(path: Path, where: str, error: BaseException) -> None:
    """Appends the error with its traceback; a file that cannot be written is only logged."""
    text = "".join(traceback.format_exception(type(error), error, error.__traceback__))
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.is_file() and path.stat().st_size > MAX_BYTES:
            os.replace(path, path.with_name(path.name + ".old"))
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(f"--- {time.strftime('%Y-%m-%d %H:%M:%S')} {where}\n{text}")
    except OSError as failure:
        logger.error("the error could not be written to %s: %s", path, failure)


def install(path: Path, config: dict, loop=None) -> bool:
    """Puts the hooks in front of the ones already there; does nothing when the option is off."""
    if not enabled(config):
        return False
    previous_hook, previous_thread_hook = sys.excepthook, threading.excepthook

    def hook(kind, error, trace):
        write(path, "unhandled error", error.with_traceback(trace))
        previous_hook(kind, error, trace)

    def thread_hook(args):
        if args.exc_value is not None:
            write(path, "unhandled error in a thread", args.exc_value.with_traceback(args.exc_traceback))
        previous_thread_hook(args)

    sys.excepthook, threading.excepthook = hook, thread_hook
    if loop is not None:

        def task_hook(running_loop, context):
            error = context.get("exception")
            if error is not None:
                write(path, "unhandled error in a background task", error)
            running_loop.default_exception_handler(context)

        loop.set_exception_handler(task_hook)
    return True
