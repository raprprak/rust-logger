use pyo3::prelude::*;
use pyo3::types::PyDict;
use std::collections::HashMap;
use std::path::{Path, PathBuf};
use std::sync::Arc;
use tokio::fs::{File, OpenOptions};
use tokio::io::{AsyncWriteExt, BufWriter};
use tokio::sync::mpsc;
use tokio::sync::Mutex;
use tokio::time::{Duration, Instant};

/// Log level enum matching Python's logging levels
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
#[repr(i32)]
pub enum LogLevel {
    Debug = 10,
    Info = 20,
    Warning = 30,
    Error = 40,
    Critical = 50,
}

impl From<i32> for LogLevel {
    fn from(level: i32) -> Self {
        match level {
            10 => LogLevel::Debug,
            20 => LogLevel::Info,
            30 => LogLevel::Warning,
            40 => LogLevel::Error,
            50 => LogLevel::Critical,
            _ => LogLevel::Info,
        }
    }
}

/// Async rotating file logger implemented in Rust
#[allow(dead_code)] // Fields are used in worker task
pub struct AsyncRotatingLogger {
    log_path: PathBuf,
    max_bytes: usize,
    backup_count: usize,
    queue: mpsc::Sender<LogMessage>,
    current_size: Arc<Mutex<usize>>,
    file_handle: Arc<Mutex<Option<BufWriter<File>>>>,
    file_created_time: Arc<Mutex<Instant>>,
    rotate_interval: Option<Duration>,
    flush_interval: Duration,
    min_level: LogLevel,
}

#[derive(Clone)]
struct LogMessage {
    level: LogLevel,
    message: String,
    timestamp: String,
    fields: HashMap<String, String>,
}

impl AsyncRotatingLogger {
    /// Create a new async rotating logger
    pub async fn new(
        log_path: PathBuf,
        max_bytes: usize,
        backup_count: usize,
        queue_size: usize,
        flush_interval_secs: f64,
        rotate_interval_secs: Option<f64>,
        min_level: i32,
    ) -> PyResult<Self> {
        // Ensure log directory exists
        if let Some(parent) = log_path.parent() {
            tokio::fs::create_dir_all(parent).await
                .map_err(|e| PyErr::new::<pyo3::exceptions::PyIOError, _>(
                    format!("Failed to create log directory: {}", e)
                ))?;
        }

        // Get current file size if exists
        let current_size = if log_path.exists() {
            tokio::fs::metadata(&log_path).await
                .map(|m| m.len() as usize)
                .unwrap_or(0)
        } else {
            0
        };

        // Open or create log file
        let file = OpenOptions::new()
            .create(true)
            .append(true)
            .open(&log_path)
            .await
            .map_err(|e| PyErr::new::<pyo3::exceptions::PyIOError, _>(
                format!("Failed to open log file: {}", e)
            ))?;

        let file_handle = Arc::new(Mutex::new(Some(BufWriter::new(file))));
        let current_size = Arc::new(Mutex::new(current_size));
        let file_created_time = Arc::new(Mutex::new(Instant::now()));

        // Create channel for log messages
        let (tx, rx) = mpsc::channel(queue_size);

        // Spawn background worker task
        let worker_log_path = log_path.clone();
        let worker_max_bytes = max_bytes;
        let worker_backup_count = backup_count;
        let worker_file_handle = file_handle.clone();
        let worker_current_size = current_size.clone();
        let worker_file_created_time = file_created_time.clone();
        let worker_rotate_interval = rotate_interval_secs.map(|s| Duration::from_secs_f64(s));
        let worker_flush_interval = Duration::from_secs_f64(flush_interval_secs);

        tokio::spawn(async move {
            Self::worker_task(
                rx,
                worker_log_path,
                worker_max_bytes,
                worker_backup_count,
                worker_file_handle,
                worker_current_size,
                worker_file_created_time,
                worker_rotate_interval,
                worker_flush_interval,
            ).await;
        });

        Ok(Self {
            log_path,
            max_bytes,
            backup_count,
            queue: tx,
            current_size,
            file_handle,
            file_created_time,
            rotate_interval: rotate_interval_secs.map(|s| Duration::from_secs_f64(s)),
            flush_interval: Duration::from_secs_f64(flush_interval_secs),
            min_level: LogLevel::from(min_level),
        })
    }

    /// Background worker task that processes log messages
    async fn worker_task(
        mut rx: mpsc::Receiver<LogMessage>,
        log_path: PathBuf,
        max_bytes: usize,
        backup_count: usize,
        file_handle: Arc<Mutex<Option<BufWriter<File>>>>,
        current_size: Arc<Mutex<usize>>,
        file_created_time: Arc<Mutex<Instant>>,
        rotate_interval: Option<Duration>,
        flush_interval: Duration,
    ) {
        let mut last_flush = Instant::now();

        loop {
            tokio::select! {
                // Receive log message
                msg = rx.recv() => {
                    match msg {
                        Some(log_msg) => {
                            // Serialize to JSON
                            let json = Self::serialize_message(&log_msg);
                            let json_bytes = json.as_bytes();
                            let message_size = json_bytes.len() + 1; // +1 for newline

                            // Check if rotation needed
                            let should_rotate = {
                                let size = *current_size.lock().await;
                                size + message_size > max_bytes
                            } || {
                                if let Some(interval) = rotate_interval {
                                    let created = *file_created_time.lock().await;
                                    created.elapsed() >= interval
                                } else {
                                    false
                                }
                            };

                            if should_rotate {
                                Self::rotate_file(
                                    &log_path,
                                    backup_count,
                                    &file_handle,
                                    &current_size,
                                    &file_created_time,
                                ).await;
                            }

                            // Write to file
                            if let Some(ref mut writer) = *file_handle.lock().await {
                                if let Err(e) = writer.write_all(json_bytes).await {
                                    eprintln!("Failed to write log: {}", e);
                                } else {
                                    if let Err(e) = writer.write_all(b"\n").await {
                                        eprintln!("Failed to write newline: {}", e);
                                    } else {
                                        *current_size.lock().await += message_size;
                                    }
                                }

                                // Periodic flush
                                if last_flush.elapsed() >= flush_interval {
                                    if let Err(e) = writer.flush().await {
                                        eprintln!("Failed to flush log: {}", e);
                                    }
                                    last_flush = Instant::now();
                                }
                            }
                        }
                        None => {
                            // Channel closed, flush and exit
                            if let Some(ref mut writer) = *file_handle.lock().await {
                                let _ = writer.flush().await;
                            }
                            break;
                        }
                    }
                }
                // Periodic flush check
                _ = tokio::time::sleep(Duration::from_millis(100)) => {
                    if last_flush.elapsed() >= flush_interval {
                        if let Some(ref mut writer) = *file_handle.lock().await {
                            let _ = writer.flush().await;
                        }
                        last_flush = Instant::now();
                    }

                    // Check time-based rotation
                    if let Some(interval) = rotate_interval {
                        let created = *file_created_time.lock().await;
                        if created.elapsed() >= interval {
                            Self::rotate_file(
                                &log_path,
                                backup_count,
                                &file_handle,
                                &current_size,
                                &file_created_time,
                            ).await;
                        }
                    }
                }
            }
        }
    }

    /// Rotate log files
    async fn rotate_file(
        log_path: &Path,
        backup_count: usize,
        file_handle: &Arc<Mutex<Option<BufWriter<File>>>>,
        current_size: &Arc<Mutex<usize>>,
        file_created_time: &Arc<Mutex<Instant>>,
    ) {
        // Close current file
        if let Some(mut writer) = file_handle.lock().await.take() {
            let _ = writer.flush().await;
        }

        // Rotate backup files
        for i in (1..backup_count).rev() {
            let src = format!("{}.{}", log_path.display(), i);
            let dst = format!("{}.{}", log_path.display(), i + 1);
            if Path::new(&src).exists() {
                let _ = tokio::fs::rename(&src, &dst).await;
            }
        }

        // Rotate current file
        let backup_path = format!("{}.1", log_path.display());
        if log_path.exists() {
            let _ = tokio::fs::rename(log_path, &backup_path).await;
        }

        // Open new file
        if let Ok(file) = OpenOptions::new()
            .create(true)
            .append(true)
            .open(log_path)
            .await
        {
            *file_handle.lock().await = Some(BufWriter::new(file));
            *current_size.lock().await = 0;
            *file_created_time.lock().await = Instant::now();
        }
    }

    /// Serialize log message to JSON
    fn serialize_message(msg: &LogMessage) -> String {
        let mut json = serde_json::Map::new();
        json.insert("timestamp".to_string(), serde_json::Value::String(msg.timestamp.clone()));
        json.insert("level".to_string(), serde_json::Value::String(
            match msg.level {
                LogLevel::Debug => "debug",
                LogLevel::Info => "info",
                LogLevel::Warning => "warning",
                LogLevel::Error => "error",
                LogLevel::Critical => "critical",
            }.to_string()
        ));
        json.insert("event".to_string(), serde_json::Value::String(msg.message.clone()));

        // Add fields
        for (key, value) in &msg.fields {
            json.insert(key.clone(), serde_json::Value::String(value.clone()));
        }

        serde_json::to_string(&json).unwrap_or_else(|_| "{}".to_string())
    }

    /// Log a message (non-blocking)
    pub async fn log(
        &self,
        level: i32,
        message: String,
        fields: HashMap<String, String>,
    ) -> Result<(), String> {
        let log_level = LogLevel::from(level);

        // Runtime optimization: skip if below minimum level
        if log_level < self.min_level {
            return Ok(());
        }

        let timestamp = chrono::Utc::now().to_rfc3339();

        let log_msg = LogMessage {
            level: log_level,
            message,
            timestamp,
            fields,
        };

        self.queue.send(log_msg).await
            .map_err(|e| format!("Failed to send log message: {}", e))?;

        Ok(())
    }

    /// Shutdown logger and flush remaining messages
    pub async fn shutdown(&self) -> Result<(), String> {
        // Drop sender to close channel
        drop(self.queue.clone());

        // Wait a bit for messages to process
        tokio::time::sleep(Duration::from_millis(100)).await;

        // Final flush
        if let Some(ref mut writer) = *self.file_handle.lock().await {
            writer.flush().await
                .map_err(|e| format!("Failed to flush on shutdown: {}", e))?;
        }

        Ok(())
    }
}

/// Python bindings using PyO3
#[pymodule]
fn rotoger_rs(_py: Python<'_>, m: &Bound<'_, PyModule>) -> PyResult<()> {
    #[pyclass]
    struct PyAsyncRotatingLogger {
        logger: Arc<tokio::sync::Mutex<Option<AsyncRotatingLogger>>>,
        rt: tokio::runtime::Runtime,
    }

    #[pymethods]
    impl PyAsyncRotatingLogger {
        #[new]
        #[pyo3(signature = (log_path, max_bytes, backup_count, queue_size = 1000, flush_interval_secs = 1.0, rotate_interval_secs = None, min_level = 20))]
        fn new(
            log_path: String,
            max_bytes: usize,
            backup_count: usize,
            queue_size: usize,
            flush_interval_secs: f64,
            rotate_interval_secs: Option<f64>,
            min_level: i32,
        ) -> PyResult<Self> {
            let rt = tokio::runtime::Runtime::new()
                .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(
                    format!("Failed to create runtime: {}", e)
                ))?;

            let log_path = PathBuf::from(log_path);
            let logger = rt.block_on(AsyncRotatingLogger::new(
                log_path,
                max_bytes,
                backup_count,
                queue_size,
                flush_interval_secs,
                rotate_interval_secs,
                min_level,
            ))?;

            Ok(Self {
                logger: Arc::new(tokio::sync::Mutex::new(Some(logger))),
                rt,
            })
        }

        fn log(&self, level: i32, message: String, fields: Option<&Bound<'_, PyDict>>) -> PyResult<()> {
            let mut fields_map = HashMap::new();
            if let Some(dict) = fields {
                for (key, value) in dict.iter() {
                    if let Ok(k) = key.extract::<String>() {
                        let v = value.to_string();
                        fields_map.insert(k, v);
                    }
                }
            }

            let logger = self.logger.clone();
            self.rt.block_on(async move {
                if let Some(ref logger) = *logger.lock().await {
                    logger.log(level, message, fields_map).await
                        .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(e))
                } else {
                    Err(PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(
                        "Logger not initialized"
                    ))
                }
            })
        }

        fn shutdown(&self) -> PyResult<()> {
            let logger = self.logger.clone();
            self.rt.block_on(async move {
                if let Some(logger) = logger.lock().await.take() {
                    logger.shutdown().await
                        .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(e))
                } else {
                    Ok(())
                }
            })
        }
    }

    m.add_class::<PyAsyncRotatingLogger>()?;
    Ok(())
}

