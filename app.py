from flask import Flask, jsonify, send_from_directory, request
from pathlib import Path
import os
import sys
import argparse
import socket
import logging

# Load environment variables from .env if available
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

app = Flask(__name__)

# Configure JSON responses to ensure consistent behavior
app.config['JSONIFY_PRETTYPRINT_REGULAR'] = False
app.config['JSON_SORT_KEYS'] = False

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Directory for serving the smoke-test HTML file
BASE_DIR = Path(__file__).resolve().parent
SMOKE_TEST_FILE = "test_index.html"


@app.route("/", methods=["GET"])
def serve_smoke_test():
    """
    Serve the smoke-test HTML file at the root endpoint.
    This allows UI preview without requiring Flask static folders.
    """
    try:
        return send_from_directory(BASE_DIR, SMOKE_TEST_FILE)
    except Exception as e:
        logger.error(f"Failed to serve {SMOKE_TEST_FILE}: {e}")
        return "Smoke test page not found.", 404


@app.route("/api/health", methods=["GET"])
def health_check():
    """
    Health check endpoint returning JSON status.
    Used for automated monitoring and readiness probes.
    """
    return jsonify({"status": "ok"}), 200


def find_free_port():
    """
    Find a free port on localhost by binding to port 0.
    Returns an integer port number.
    """
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("", 0))
        return s.getsockname()[1]


def parse_cli_args():
    """
    Parse command line arguments for host and port overrides.
    Returns a tuple (host, port).
    """
    parser = argparse.ArgumentParser(description="Run the Carpool Flask server.")
    parser.add_argument(
        "--host",
        type=str,
        default=None,
        help="Host IP address to bind the server (default: 0.0.0.0)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=None,
        help="Port number to bind the server (default: env PREVIEW_SERVER_PORT or PORT or random free port)",
    )
    args, unknown = parser.parse_known_args()
    return args.host, args.port


def get_server_config():
    """
    Determine the host and port to run the Flask server on.
    Priority:
    1. CLI arguments
    2. Environment variables PREVIEW_SERVER_PORT or PORT
    3. Defaults: host=0.0.0.0, port=random free port
    """
    host_cli, port_cli = parse_cli_args()

    host = host_cli if host_cli else "0.0.0.0"

    if port_cli is not None:
        port = port_cli
    else:
        env_port = os.getenv("PREVIEW_SERVER_PORT") or os.getenv("PORT")
        if env_port and env_port.isdigit():
            port = int(env_port)
        else:
            port = find_free_port()

    return host, port


if __name__ == "__main__":
    host, port = get_server_config()
    logger.info(f"Starting Carpool Flask server on {host}:{port}")
    # Critical: debug=False to avoid multiprocessing semaphore leaks
    app.run(host=host, port=port, debug=False)