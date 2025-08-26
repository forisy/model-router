#!/usr/bin/env python3
"""
Configuration change notifier for Model Router Backend
This service monitors configuration file changes and notifies all processes to reload.
"""

import os
import sys
import logging
import time
import signal
import json
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from modules.utils.path_manager import path_manager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger('config_notifier')

class ConfigChangeHandler(FileSystemEventHandler):
    """Handle configuration file changes"""
    
    def __init__(self, config_dir):
        super().__init__()
        self.config_dir = config_dir
        self.last_notification = 0
        self.notification_cooldown = 2  # Seconds between notifications
        
    def on_modified(self, event):
        """Handle file modification events"""
        if not event.is_directory:
            filename = os.path.basename(event.src_path)
            if filename == 'config.json':
                # Add cooldown to prevent multiple rapid notifications
                current_time = time.time()
                if current_time - self.last_notification > self.notification_cooldown:
                    self.last_notification = current_time
                    self.notify_config_change()
                    
    def notify_config_change(self):
        """Notify all processes about configuration change"""
        logger.info("Configuration file changed, notifying all processes...")
        
        # Create a notification file that other processes can detect
        notification_file = os.path.join(self.config_dir, '.config_changed')
        try:
            with open(notification_file, 'w') as f:
                json.dump({
                    'timestamp': time.time(),
                    'message': 'Configuration changed, please reload'
                }, f)
            logger.info("Configuration change notification created")
        except Exception as e:
            logger.error(f"Failed to create notification file: {e}")

class ConfigNotifier:
    """Main configuration notifier service"""
    
    def __init__(self):
        self.observer = None
        self.handler = None
        self.running = True
        
    def start(self):
        """Start the configuration notifier service"""
        try:
            # Create file system event handler
            self.handler = ConfigChangeHandler(path_manager.config_dir)
            
            # Create observer and start monitoring
            self.observer = Observer()
            self.observer.schedule(
                self.handler, 
                path_manager.config_dir, 
                recursive=False
            )
            self.observer.start()
            
            logger.info(f"Config notifier started, monitoring: {path_manager.config_dir}")
            
            # Keep running
            while self.running:
                time.sleep(1)
                
        except Exception as e:
            logger.error(f"Error in config notifier: {e}")
            
    def stop(self):
        """Stop the configuration notifier service"""
        self.running = False
        if self.observer:
            self.observer.stop()
            self.observer.join()
        logger.info("Config notifier stopped")
        
    def signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        logger.info(f"Received signal {signum}, shutting down...")
        self.stop()
        sys.exit(0)

def main():
    """Main entry point"""
    logger.info("Starting Configuration Notifier Service")
    
    notifier = ConfigNotifier()
    
    # Set up signal handlers
    signal.signal(signal.SIGTERM, notifier.signal_handler)
    signal.signal(signal.SIGINT, notifier.signal_handler)
    
    try:
        notifier.start()
    except KeyboardInterrupt:
        logger.info("Received interrupt signal, shutting down...")
    finally:
        notifier.stop()

if __name__ == "__main__":
    main()