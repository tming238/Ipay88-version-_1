import http.server, urllib.parse
from socketserver import TCPServer
from config import MERCHANT_KEY, PORT
from signature_service import SignatureService
from storage_service import StorageService
from view import Ipay88View
from controller import Ipay88Controller


class AppHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        self.controller = Ipay88Controller(
            SignatureService(MERCHANT_KEY),
            StorageService(),
            Ipay88View()
        )
        super().__init__(*args, **kwargs)

    def do_GET(self):
        if self.path == "/":
            self.path = "/index.html"
        return http.server.SimpleHTTPRequestHandler.do_GET(self)
    
    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        post_data = self.rfile.read(length).decode("utf-8")
        fields = urllib.parse.parse_qs(post_data)

        match self.path:
            case "/create_request":
                self.controller.handle_create_request(self, fields)
            case "/ipay88/response":
                self.controller.handle_response(self, fields)
            case "/ipay88/backend":
                self.controller.handle_backend(self, fields)
            case _:
                self.send_text("Not Found", 404)

    def send_html(self, html_response):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(html_response.encode("utf-8"))

    def send_text(self, text, status=200):
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(text.encode("utf-8"))


if __name__ == "__main__":
    with TCPServer(("", PORT), AppHandler) as httpd:
        print(f"Server running on http://localhost:{PORT}")
        httpd.serve_forever()