"""Serve the static atlas and allow-listed local source PDFs on loopback only."""
import argparse
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

APP=Path(__file__).resolve().parent
ROOT=APP.parent


class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,directory=str(APP/'dist'),**kwargs)

    def do_GET(self):
        path=urlsplit(self.path).path
        if path.startswith('/source-pdfs/'):
            paper_id=path.rsplit('/',1)[-1].removesuffix('.pdf')
            papers=json.loads((APP/'cache/verified-papers.json').read_text())
            paper=next((p for p in papers if p['id']==paper_id),None)
            if paper is None:
                self.send_error(404);return
            pdf=(ROOT/paper['pdf']).resolve()
            if not pdf.is_relative_to((ROOT/'pdfs').resolve()):
                self.send_error(403);return
            data=pdf.read_bytes();self.send_response(200)
            self.send_header('Content-Type','application/pdf')
            self.send_header('Content-Length',str(len(data)))
            self.send_header('Content-Disposition','inline')
            self.end_headers();self.wfile.write(data);return
        super().do_GET()

    def end_headers(self):
        self.send_header('X-Content-Type-Options','nosniff')
        super().end_headers()


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=8891)
    args=parser.parse_args()
    server=ThreadingHTTPServer(('127.0.0.1',args.port),Handler)
    print(f'Research Atlas: http://127.0.0.1:{args.port}',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
