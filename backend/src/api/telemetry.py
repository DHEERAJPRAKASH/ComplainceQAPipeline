# Azure OpenTelemetry Integration

import os
import logging
from azure.monitor.opentelemetry import configure_azure_monitor

logger = logging.getLogger("brand-guardian.-telemetry")

# Configure Azure OpenTelemetry
def setup_telemetry():
    '''
    Initializers Azure Monitor OpenTelemetry
    Tracks: HTTP requests, database queries, errors, performance metrics
    Sends this data to azure monitor

    It auto captures every API request
    NO need to manually log each endpoint
    '''

    # Retrieve connection string from environment
    connection_string = os.getenv("APPLICATION_INSIGHTS_CONNECTION_STRING")

    if not connection_string:
        logger.warning("No instrumentation key found. Telemetry is DISABLED")
        return
    
    # Configure Azure Monitor
    try:
        configure_azure_monitor(
            connection_string=connection_string,
            disable_offline_storage=True
        )
        
        logger.info("Azure OpenTelemetry initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize Azure OpenTelemetry: {e}")
        raise
