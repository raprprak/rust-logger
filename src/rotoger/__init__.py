import asyncio
import logging
import os
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path
from threading import Lock
from typing import Optional

import aiofiles
import aiofiles.os
import orjson
import structlog
from attrs import define, field
from whenever._whenever import Instant


class SingletonMetaNoArgs(type):
    _instances = {}

    _lock: Lock = Lock()

    def __call__(cls):
        with cls._lock:
            if cls not in cls._instances:
                instance = super().__call__()
                cls._instances[cls] = instance
        return cls._instances[cls]


class RotatingBytesLogger:
    """Logger that respects RotatingFileHandler's rotation capabilities."""

    def __init__(self, handler):
        self.handler = handler

    def msg(self, message):
        """Process a message and pass it through the handler's emit method."""
        if isinstance(message, bytes):
            message = message.decode("utf-8")

        # Create a log record that will trigger rotation checks
        record = logging.LogRecord(
            name="structlog",
            level=logging.INFO,
            pathname="",
            lineno=0,
            msg=message.rstrip("\n"),
            args=(),
            exc_info=None
        )

        # Check if rotation is needed before emitting
        if self.handler.shouldRollover(record):
            self.handler.doRollover()

        # Emit the record through the handler
        self.handler.emit(record)

    # Required methods to make it compatible with structlog
    def debug(self, message):
        self.msg(message)

    def info(self, message):
        self.msg(message)

    def warning(self, message):
        self.msg(message)

    def error(self, message):
        self.msg(message)

    def critical(self, message):
        self.msg(message)


class TimeAndSizeRotatingFileHandler(RotatingFileHandler):
    """Custom handler that supports both size and time-based rotation."""
    
    def __init__(
        self,
        filename,
        maxBytes=0,
        backupCount=0,
        encoding=None,
        delay=False,
        rotate_interval_seconds=None,
    ):
        super().__init__(filename, maxBytes, backupCount, encoding, delay)
        self.rotate_interval_seconds = rotate_interval_seconds
        self.file_created_time = time.time()
        
        # Get file creation/modification time if file exists
        if os.path.exists(filename):
            try:
                self.file_created_time = os.path.getmtime(filename)
            except OSError:
                self.file_created_time = time.time()
    
    def shouldRollover(self, record):
        """Check if rollover should occur based on size or time."""
        # Check size-based rotation (from parent class)
        if super().shouldRollover(record):
            return True
        
        # Check time-based rotation
        if self.rotate_interval_seconds and self.rotate_interval_seconds > 0:
            current_time = time.time()
            elapsed = current_time - self.file_created_time
            if elapsed >= self.rotate_interval_seconds:
                return True
        
        return False
    
    def doRollover(self):
        """Perform rollover and reset file creation time."""
        super().doRollover()
        self.file_created_time = time.time()


class RotatingBytesLoggerFactory:
    """Factory that creates loggers that respect file rotation."""

    def __init__(self, handler):
        self.handler = handler

    def __call__(self, *args, **kwargs):
        return RotatingBytesLogger(self.handler)


@define
class Rotoger(metaclass=SingletonMetaNoArgs):
    _logger: structlog.BoundLogger = field(init=False)

    def __attrs_post_init__(self):
        _log_dir = Path(os.environ.get("ROTOGER_LOG_PATH", "."))
        _log_dir.mkdir(parents=True, exist_ok=True)
        _log_date = Instant.now().py_datetime().strftime("%Y%m%d")
        _log_path = _log_dir / f"{_log_date}_{os.getpid()}.log"
        
        _max_bytes = int(os.environ.get("ROTOGER_LOG_MAX_BYTES", 10 * 1024 * 1024))
        _backup_count = int(os.environ.get("ROTOGER_LOG_BACKUP_COUNT", 5))
        _rotate_interval = os.environ.get("ROTOGER_ROTATE_INTERVAL_SECONDS")
        _rotate_interval_seconds = int(_rotate_interval) if _rotate_interval else None
        
        _handler = TimeAndSizeRotatingFileHandler(
            filename=_log_path,
            maxBytes=_max_bytes,
            backupCount=_backup_count,
            encoding="utf-8",
            rotate_interval_seconds=_rotate_interval_seconds,
        )
        structlog.configure(
            cache_logger_on_first_use=True,
            wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
            processors=[
                structlog.contextvars.merge_contextvars,
                structlog.processors.add_log_level,
                structlog.processors.format_exc_info,
                structlog.processors.TimeStamper(fmt="iso", utc=True),
                structlog.processors.JSONRenderer(serializer=orjson.dumps),
            ],
            logger_factory=RotatingBytesLoggerFactory(_handler)
        )
        self._logger = structlog.get_logger()

    def get_logger(self) -> structlog.BoundLogger:
        return self._logger


class AsyncRotatingFileLogger:
    """Async logger with queue-based logging and file rotation."""

    def __init__(
        self,
        log_path: Path,
        max_bytes: int,
        backup_count: int,
        queue_size: int = 1000,
        flush_interval: float = 1.0,
        rotate_interval_seconds: Optional[float] = None,
    ):
        self.log_path = log_path
        self.max_bytes = max_bytes
        self.backup_count = backup_count
        self.queue: asyncio.Queue = asyncio.Queue(maxsize=queue_size)
        self.current_size = 0
        self._worker_task: Optional[asyncio.Task] = None
        self._shutdown = False
        self._file_handle: Optional[aiofiles.threadpool.binary.AsyncBufferedIOBase] = None
        self.flush_interval = flush_interval
        self._last_flush_time = 0.0
        self.rotate_interval_seconds = rotate_interval_seconds
        self.file_created_time = 0.0

    async def start(self):
        """Start the background logging task."""
        # Initialize file and get current size
        if await aiofiles.os.path.exists(self.log_path):
            stat = await aiofiles.os.stat(self.log_path)
            self.current_size = stat.st_size
            self.file_created_time = stat.st_mtime
        else:
            self.current_size = 0
            self.file_created_time = time.time()

        self._file_handle = await aiofiles.open(self.log_path, mode="ab")
        self._last_flush_time = time.time()
        self._worker_task = asyncio.create_task(self._log_worker())

    async def stop(self):
        """Stop the background logging task and flush remaining logs."""
        self._shutdown = True
        if self._worker_task:
            try:
                await self._worker_task
            except Exception:
                pass  # Ignore errors during shutdown
        if self._file_handle:
            try:
                # Final flush before closing
                await self._file_handle.flush()
                await self._file_handle.close()
            except Exception:
                pass  # Ignore errors if event loop is closing

    async def _rotate(self):
        """Rotate log files."""
        if self._file_handle:
            await self._file_handle.close()

        # Rotate existing backup files
        for i in range(self.backup_count - 1, 0, -1):
            src = f"{self.log_path}.{i}"
            dst = f"{self.log_path}.{i + 1}"
            if await aiofiles.os.path.exists(src):
                if await aiofiles.os.path.exists(dst):
                    await aiofiles.os.remove(dst)
                await aiofiles.os.rename(src, dst)

        # Rotate current log file
        dst = f"{self.log_path}.1"
        if await aiofiles.os.path.exists(dst):
            await aiofiles.os.remove(dst)
        await aiofiles.os.rename(self.log_path, dst)

        # Open new log file and reset tracking
        self.current_size = 0
        self.file_created_time = time.time()
        self._file_handle = await aiofiles.open(self.log_path, mode="ab")

    async def _log_worker(self):
        """Background worker that processes log messages from queue."""
        while not self._shutdown or not self.queue.empty():
            try:
                # Wait for messages with timeout to check shutdown flag
                # Use smaller timeout to allow periodic flushing
                timeout = min(0.1, self.flush_interval / 10) if self.flush_interval > 0 else 0.1
                message = await asyncio.wait_for(self.queue.get(), timeout=timeout)
                
                if isinstance(message, bytes):
                    message_bytes = message
                else:
                    message_bytes = message.encode("utf-8")

                if not message_bytes.endswith(b"\n"):
                    message_bytes += b"\n"

                message_size = len(message_bytes)

                # Check if rotation is needed (size or time based)
                should_rotate = False
                
                # Check size-based rotation
                if self.current_size + message_size > self.max_bytes:
                    should_rotate = True
                
                # Check time-based rotation
                if not should_rotate and self.rotate_interval_seconds and self.rotate_interval_seconds > 0:
                    current_time = time.time()
                    elapsed = current_time - self.file_created_time
                    if elapsed >= self.rotate_interval_seconds:
                        should_rotate = True
                
                if should_rotate:
                    await self._rotate()

                # Write to file
                if self._file_handle:
                    await self._file_handle.write(message_bytes)
                    self.current_size += message_size
                    
                    # Periodic flush based on interval
                    current_time = time.time()
                    if self.flush_interval > 0 and (current_time - self._last_flush_time) >= self.flush_interval:
                        await self._file_handle.flush()
                        self._last_flush_time = current_time
                    elif self.flush_interval <= 0:
                        # Flush immediately if interval is 0 or negative
                        await self._file_handle.flush()

                self.queue.task_done()

            except asyncio.TimeoutError:
                # Periodic flush even when no messages
                current_time = time.time()
                
                if self.flush_interval > 0 and self._file_handle:
                    if (current_time - self._last_flush_time) >= self.flush_interval:
                        await self._file_handle.flush()
                        self._last_flush_time = current_time
                
                # Check time-based rotation even when no messages
                if (
                    self.rotate_interval_seconds 
                    and self.rotate_interval_seconds > 0 
                    and self._file_handle
                ):
                    elapsed = current_time - self.file_created_time
                    if elapsed >= self.rotate_interval_seconds:
                        await self._rotate()
                
                continue
            except Exception as e:
                # Log errors to stderr to avoid infinite loops
                print(f"Error in async logger worker: {e}", file=__import__('sys').stderr)

    async def log(self, message: str):
        """Add a log message to the queue (non-blocking)."""
        try:
            await self.queue.put(message)
        except asyncio.QueueFull:
            # If queue is full, log to stderr
            print(f"Log queue full, dropping message: {message[:100]}", file=__import__('sys').stderr)


class AsyncStructlogLogger:
    """Adapter to make AsyncRotatingFileLogger work with structlog."""

    def __init__(self, async_logger: AsyncRotatingFileLogger, min_level: int = logging.INFO):
        self.async_logger = async_logger
        self.min_level = min_level
        
        # Level mapping for optimization
        self._level_map = {
            logging.DEBUG: logging.DEBUG,
            logging.INFO: logging.INFO,
            logging.WARNING: logging.WARNING,
            logging.ERROR: logging.ERROR,
            logging.CRITICAL: logging.CRITICAL,
        }

    def _should_log(self, level: int) -> bool:
        """Check if we should log at this level (runtime optimization)."""
        return level >= self.min_level

    def msg(self, message, level: int = logging.INFO):
        """Process a message and add to async queue."""
        # Runtime optimization: skip if level is too low
        if not self._should_log(level):
            return
        
        if isinstance(message, bytes):
            message = message.decode("utf-8")
        
        # Create task to log asynchronously
        asyncio.create_task(self.async_logger.log(message.rstrip("\n")))

    def debug(self, message):
        if self._should_log(logging.DEBUG):
            self.msg(message, level=logging.DEBUG)

    def info(self, message):
        if self._should_log(logging.INFO):
            self.msg(message, level=logging.INFO)

    def warning(self, message):
        if self._should_log(logging.WARNING):
            self.msg(message, level=logging.WARNING)

    def error(self, message):
        if self._should_log(logging.ERROR):
            self.msg(message, level=logging.ERROR)

    def critical(self, message):
        if self._should_log(logging.CRITICAL):
            self.msg(message, level=logging.CRITICAL)


class AsyncStructlogLoggerFactory:
    """Factory for creating structlog-compatible async loggers."""

    def __init__(self, async_logger: AsyncRotatingFileLogger, min_level: int = logging.INFO):
        self.async_logger = async_logger
        self.min_level = min_level

    def __call__(self, *args, **kwargs):
        return AsyncStructlogLogger(self.async_logger, min_level=self.min_level)


class AsyncSingletonMeta(type):
    """Thread-safe singleton metaclass for async classes."""
    _instances = {}
    _lock: Lock = Lock()

    def __call__(cls):
        with cls._lock:
            if cls not in cls._instances:
                instance = super().__call__()
                cls._instances[cls] = instance
        return cls._instances[cls]


@define
class AsyncRotoger(metaclass=AsyncSingletonMeta):
    """Async version of Rotoger with non-blocking queue-based logging."""
    
    _logger: Optional[structlog.BoundLogger] = field(init=False, default=None)
    _async_file_logger: Optional[AsyncRotatingFileLogger] = field(init=False, default=None)
    _initialized: bool = field(init=False, default=False)

    async def initialize(self):
        """Initialize the async logger. Must be called before use."""
        if self._initialized:
            return

        _log_dir = Path(os.environ.get("ROTOGER_LOG_PATH", "."))
        _log_dir.mkdir(parents=True, exist_ok=True)
        _log_date = Instant.now().py_datetime().strftime("%Y%m%d")
        _log_path = _log_dir / f"{_log_date}_{os.getpid()}.log"
        
        _max_bytes = int(os.environ.get("ROTOGER_LOG_MAX_BYTES", 10 * 1024 * 1024))
        _backup_count = int(os.environ.get("ROTOGER_LOG_BACKUP_COUNT", 5))
        _queue_size = int(os.environ.get("ROTOGER_QUEUE_SIZE", 1000))
        _flush_interval = float(os.environ.get("ROTOGER_FLUSH_INTERVAL", 1.0))
        _rotate_interval = os.environ.get("ROTOGER_ROTATE_INTERVAL_SECONDS")
        _rotate_interval_seconds = float(_rotate_interval) if _rotate_interval else None
        
        # Get log level for optimization
        _log_level_str = os.environ.get("ROTOGER_LOG_LEVEL", "INFO").upper()
        _log_level_map = {
            "DEBUG": logging.DEBUG,
            "INFO": logging.INFO,
            "WARNING": logging.WARNING,
            "ERROR": logging.ERROR,
            "CRITICAL": logging.CRITICAL,
        }
        _min_log_level = _log_level_map.get(_log_level_str, logging.INFO)

        self._async_file_logger = AsyncRotatingFileLogger(
            log_path=_log_path,
            max_bytes=_max_bytes,
            backup_count=_backup_count,
            queue_size=_queue_size,
            flush_interval=_flush_interval,
            rotate_interval_seconds=_rotate_interval_seconds,
        )
        
        await self._async_file_logger.start()

        structlog.configure(
            cache_logger_on_first_use=True,
            wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
            processors=[
                structlog.contextvars.merge_contextvars,
                structlog.processors.add_log_level,
                structlog.processors.format_exc_info,
                structlog.processors.TimeStamper(fmt="iso", utc=True),
                structlog.processors.JSONRenderer(serializer=orjson.dumps),
            ],
            logger_factory=AsyncStructlogLoggerFactory(self._async_file_logger, min_level=_min_log_level)
        )
        
        self._logger = structlog.get_logger()
        self._initialized = True

    async def shutdown(self):
        """Gracefully shutdown the async logger, flushing all pending logs."""
        if self._async_file_logger:
            await self._async_file_logger.stop()

    def get_logger(self) -> structlog.BoundLogger:
        """Get the logger instance. Must call initialize() first."""
        if not self._initialized:
            raise RuntimeError(
                "AsyncRotoger not initialized. Call 'await AsyncRotoger().initialize()' first."
            )
        return self._logger

    async def __aenter__(self):
        """Async context manager entry."""
        await self.initialize()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.shutdown()
        return False

