from flask import Flask, jsonify, send_from_directory, request
from pathlib import Path
import os
import sys
import argparse
import socket
import logging

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

app = Flask(__name__)

# Configure JSON responses to ensure consistent content type and charset
app.config['JSONIFY_PRETTYPRINT_REGULAR'] = False
app.config['JSON_SORT_KEYS'] = False

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@app.route("/", methods=["GET"])
def serve_smoke_test():
    """
    Serve the smoke-test HTML file located in the same directory as this script.
    This allows preview rendering without requiring Flask static folders.
    """
    base_dir = Path(__file__).resolve().parent
    filename = "test_index.html"
    file_path = base_dir / filename
    if not file_path.is_file():
        logger.error(f"Smoke test file '{filename}' not found in {base_dir}")
        return "Smoke test file not found.", 404
    return send_from_directory(str(base_dir), filename)


@app.route("/api/health", methods=["GET"])
def health_check():
    """
    Health check endpoint for automated monitoring.
    Returns a simple JSON indicating the service status.
    """
    return jsonify({"status": "ok"}), 200


def find_free_port():
    """
    Find a free port on localhost by binding to port 0.
    Returns the port number.
    """
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("", 0))
        return s.getsockname()[1]


def parse_cli_args():
    """
    Parse command line arguments for host and port.
    """
    parser = argparse.ArgumentParser(description="Run the Carpool backend Flask server.")
    parser.add_argument("--host", type=str, default="0.0.0.0", help="Host to listen on (default: 0.0.0.0)")
    parser.add_argument("--port", type=int, help="Port to listen on (default: env PREVIEW_SERVER_PORT or PORT or random free port)")
    args, unknown = parser.parse_known_args()
    return args.host, args.port


if __name__ == "__main__":
    host, port = parse_cli_args()

    # Environment variable overrides
    env_port = os.getenv("PREVIEW_SERVER_PORT") or os.getenv("PORT")
    if port is None:
        if env_port and env_port.isdigit():
            port = int(env_port)
        else:
            port = find_free_port()

    logger.info(f"Starting Flask app on {host}:{port}")
    # Run with debug=False to avoid multiprocessing semaphore leaks
    app.run(host=host, port=port, debug=False)