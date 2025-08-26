#!/usr/bin/env python3
"""
Production entry point for Model Router Backend
This script starts both the web server and the sync service correctly in production.
"""

import os
import sys
import logging
import subprocess
import threading
import time
import signal

# Add the project root to the sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.models import ModelManager, ModelSyncService
from modules.utils.path_manager import path_manager
from modules.config_notifier import ConfigNotifier

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger('production_entry')

class ProductionManager:
    def __init__(self):
        self.model_manager = None
        self.model_sync_service = None
        self.config_notifier = None
        self.gunicorn_process = None
        self.sync_thread = None
        self.config_notifier_thread = None
        self.running = True
        
    def start_sync_service(self):
        """Start the model sync service"""
        try:
            # Initialize model manager and sync service
            self.model_manager = ModelManager(db_path=f'sqlite:///{path_manager.db_path}')
            self.model_sync_service = ModelSyncService(self.model_manager)
            
            # Start the sync service
            self.model_sync_service.start()
            logger.info("Model sync service started successfully")
            
            # Keep the service running
            while self.running:
                time.sleep(1)
                
        except Exception as e:
            logger.error(f"Failed to start model sync service: {e}")
            
    def stop_sync_service(self):
        """Stop the model sync service"""
        if self.model_sync_service:
            try:
                self.model_sync_service.stop()
                logger.info("Model sync service stopped")
            except Exception as e:
                logger.error(f"Error stopping model sync service: {e}")
    
    def start_config_notifier(self):
        """Start the configuration notifier service"""
        try:
            self.config_notifier = ConfigNotifier()
            self.config_notifier.start()
            logger.info("Config notifier service started successfully")
        except Exception as e:
            logger.error(f"Failed to start config notifier service: {e}")
            
    def stop_config_notifier(self):
        """Stop the configuration notifier service"""
        if self.config_notifier:
            try:
                self.config_notifier.stop()
                logger.info("Config notifier service stopped")
            except Exception as e:
                logger.error(f"Error stopping config notifier service: {e}")
    
    def start_web_server(self):
        """Start the Gunicorn web server"""
        try:
            # Start Gunicorn as a subprocess with optimized settings for streaming
            self.gunicorn_process = subprocess.Popen([
                'gunicorn', 
                '--bind', '0.0.0.0:5000', 
                '--workers', '4',
                '--worker-class', 'gevent',  # 使用gevent worker以更好地支持流式响应
                '--keep-alive', '60',  # 增加keep-alive时间以维持长连接
                '--timeout', '120',  # 增加超时时间以防止worker被错误地重启
                '--max-requests', '1000',  # 设置最大请求数，防止内存泄漏
                '--max-requests-jitter', '100',  # 添加抖动以防止所有worker同时重启
                'wsgi:app'
            ])
            logger.info("Gunicorn web server started with PID: %d", self.gunicorn_process.pid)
            return self.gunicorn_process
        except Exception as e:
            logger.error(f"Failed to start Gunicorn web server: {e}")
            return None
            
    def stop_web_server(self):
        """Stop the Gunicorn web server"""
        if self.gunicorn_process:
            try:
                self.gunicorn_process.terminate()
                self.gunicorn_process.wait(timeout=10)
                logger.info("Gunicorn web server stopped")
            except subprocess.TimeoutExpired:
                logger.warning("Gunicorn web server did not terminate gracefully, force killing...")
                self.gunicorn_process.kill()
                self.gunicorn_process.wait()
            except Exception as e:
                logger.error(f"Error stopping Gunicorn web server: {e}")
    
    def signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        logger.info(f"Received signal {signum}, shutting down...")
        self.running = False
        self.stop_config_notifier()
        self.stop_sync_service()
        self.stop_web_server()
        sys.exit(0)
        
    def run(self):
        """Main run loop"""
        # Set up signal handlers
        signal.signal(signal.SIGTERM, self.signal_handler)
        signal.signal(signal.SIGINT, self.signal_handler)
        
        try:
            # Start config notifier service
            self.config_notifier_thread = threading.Thread(target=self.start_config_notifier, daemon=True)
            self.config_notifier_thread.start()
            
            # Start sync service in a separate thread
            self.sync_thread = threading.Thread(target=self.start_sync_service, daemon=True)
            self.sync_thread.start()
            
            # Start web server
            self.start_web_server()
            
            # Wait for Gunicorn process to complete
            if self.gunicorn_process:
                self.gunicorn_process.wait()
                
        except Exception as e:
            logger.error(f"Error in production manager: {e}")
        finally:
            self.stop_config_notifier()
            self.stop_sync_service()

def main():
    """Main entry point"""
    logger.info("Starting Model Router Backend in production mode")
    
    manager = ProductionManager()
    manager.run()

if __name__ == "__main__":
    main()