#!/usr/bin/env python
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tesseract_geometry import tesseract_structure

PROJECT = Path(__file__).resolve().parent
HTML_FILE = PROJECT / "tesseract_spatial_0_4_1.html"

class SpatialIntelligenceHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path in ("/", "/index.html"):
            if not HTML_FILE.exists():
                self.send_error(404, "Spatial Intelligence interface not created")
                return
            content = HTML_FILE.read_bytes()
            content_type = "text/html; charset=utf-8"

        elif self.path == "/geometry":
            structure = tesseract_structure()
            data = {
                "vertices": structure["vertices"].tolist(),
                "edges": structure["edges"],
                "square_faces": structure["square_faces"],
                "cubic_cells": structure["cubic_cells"]
            }
            content = json.dumps(data).encode("utf-8")
            content_type = "application/json"

        else:
            self.send_error(404, "Not found")
            return

        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, fmt, *args):
        print("[NEXUS INTELLIGENCE]", fmt % args)

if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 8769), SpatialIntelligenceHandler)
    print("NEXUS DIGITAL TESSERACT — SPATIAL INTELLIGENCE 0.4.1 — DARK SPECTRUM")
    print("Chrome: http://127.0.0.1:8769/")
    print("Geometry endpoint: /geometry")
    print("Press Ctrl+C to stop.")
    server.serve_forever()
