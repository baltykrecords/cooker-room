"""python -m cooker.web [--host 127.0.0.1] [--port 8000]"""
import argparse
import logging

import uvicorn

from .app import create_app
from .notice import Server


def main():
    parser = argparse.ArgumentParser(description="Cooker Room Song Analyzer as a web application")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    # one process: the open sessions and the analysis queue live in its memory
    app = create_app()
    Server(uvicorn.Config(app, host=args.host, port=args.port, workers=1, proxy_headers=False, server_header=False), app).run()


if __name__ == "__main__":
    main()
