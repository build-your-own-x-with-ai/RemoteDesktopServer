"""
Logging configuration for the remote desktop server.
"""

import logging
import logging.handlers
import os
from datetime import datetime
from pathlib import Path


class ColoredFormatter(logging.Formatter):
    """Colored log formatter for console output"""
    
    # ANSI color codes
    COLORS = {
        'DEBUG': '\033[36m',      # Cyan
        'INFO': '\033[32m',       # Green
        'WARNING': '\033[33m',    # Yellow
        'ERROR': '\033[31m',      # Red
        'CRITICAL': '\033[35m',   # Magenta
    }
    RESET = '\033[0m'
    
    def format(self, record):
        # Add color to level name
        levelname = record.levelname
        if levelname in self.COLORS:
            record.levelname = f"{self.COLORS[levelname]}{levelname}{self.RESET}"
        
        # Format the message
        result = super().format(record)
        
        # Reset levelname for other handlers
        record.levelname = levelname
        
        return result


def setup_logging(log_level=logging.INFO, log_dir='logs', enable_console=True, enable_file=True):
    """
    Setup logging configuration.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_dir: Directory for log files
        enable_console: Enable console logging
        enable_file: Enable file logging
    """
    # Create logs directory
    if enable_file:
        Path(log_dir).mkdir(exist_ok=True)
    
    # Create root logger
    logger = logging.getLogger()
    logger.setLevel(log_level)
    
    # Remove existing handlers
    logger.handlers.clear()
    
    # Console handler with colors
    if enable_console:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(log_level)
        console_formatter = ColoredFormatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_handler.setFormatter(console_formatter)
        logger.addHandler(console_handler)
    
    # File handler with rotation
    if enable_file:
        # Main log file
        log_file = os.path.join(log_dir, 'remote_desktop.log')
        file_handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=10 * 1024 * 1024,  # 10 MB
            backupCount=5
        )
        file_handler.setLevel(log_level)
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)
        
        # Error log file
        error_log_file = os.path.join(log_dir, 'errors.log')
        error_handler = logging.handlers.RotatingFileHandler(
            error_log_file,
            maxBytes=10 * 1024 * 1024,  # 10 MB
            backupCount=5
        )
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(file_formatter)
        logger.addHandler(error_handler)
    
    return logger


def get_logger(name):
    """
    Get a logger instance.
    
    Args:
        name: Logger name (usually __name__)
    
    Returns:
        Logger instance
    """
    return logging.getLogger(name)


class PerformanceLogger:
    """Logger for performance metrics"""
    
    def __init__(self, log_dir='logs'):
        self.log_dir = log_dir
        Path(log_dir).mkdir(exist_ok=True)
        
        # Create performance log file
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        self.log_file = os.path.join(log_dir, f'performance_{timestamp}.csv')
        
        # Write header
        with open(self.log_file, 'w') as f:
            f.write('timestamp,fps,latency_ms,cpu_percent,memory_mb,bandwidth_kbps\n')
    
    def log_metrics(self, fps, latency, cpu, memory, bandwidth):
        """Log performance metrics"""
        timestamp = datetime.now().isoformat()
        with open(self.log_file, 'a') as f:
            f.write(f'{timestamp},{fps},{latency},{cpu},{memory},{bandwidth}\n')


class DebugLogger:
    """Logger for debugging information"""
    
    def __init__(self, enabled=False):
        self.enabled = enabled
        self.logger = get_logger('debug')
    
    def log_frame(self, frame_id, size, encoding_time):
        """Log frame information"""
        if self.enabled:
            self.logger.debug(
                f"Frame {frame_id}: size={size} bytes, encoding_time={encoding_time:.3f}s"
            )
    
    def log_input_event(self, event_type, details):
        """Log input event"""
        if self.enabled:
            self.logger.debug(f"Input event: {event_type} - {details}")
    
    def log_network_stats(self, bytes_sent, bytes_received, latency):
        """Log network statistics"""
        if self.enabled:
            self.logger.debug(
                f"Network: sent={bytes_sent} bytes, received={bytes_received} bytes, "
                f"latency={latency:.3f}ms"
            )
    
    def log_connection(self, client_id, action, details=''):
        """Log connection events"""
        if self.enabled:
            self.logger.debug(f"Connection [{client_id}]: {action} - {details}")


# Example usage
if __name__ == '__main__':
    # Setup logging
    setup_logging(log_level=logging.DEBUG)
    
    # Get logger
    logger = get_logger(__name__)
    
    # Test logging
    logger.debug('This is a debug message')
    logger.info('This is an info message')
    logger.warning('This is a warning message')
    logger.error('This is an error message')
    logger.critical('This is a critical message')
    
    # Test performance logger
    perf_logger = PerformanceLogger()
    perf_logger.log_metrics(fps=30, latency=50, cpu=25, memory=380, bandwidth=4000)
    
    # Test debug logger
    debug_logger = DebugLogger(enabled=True)
    debug_logger.log_frame(frame_id=1, size=50000, encoding_time=0.033)
    debug_logger.log_input_event('mouse_click', {'x': 100, 'y': 200, 'button': 'left'})
