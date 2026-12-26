#!/usr/bin/env python3
"""Technical control only: one client over a Unix socket, operator via stdin.

Mount only the socket into the disposable OpenCode environment, not this
process's stdin, private directory, upstream command, DB or working directory.
The adapter's stdio is MCP, never an operator channel.
"""
import argparse
import json
import os
from pathlib import Path
import selectors
import socket
import stat
import subprocess
import sys

from puente_rutas_exploratorio import PilotBridge

MAX_LINE = 4 * 1024 * 1024


def client(path):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
        conn.connect(str(path))

        with selectors.DefaultSelector() as ready:
            ready.register(0, selectors.EVENT_READ, 'input')
            ready.register(conn, selectors.EVENT_READ, 'socket')
            while True:
                for key, _ in ready.select():
                    if key.data == 'input':
                        chunk = os.read(0, 65536)
                        if chunk:
                            conn.sendall(chunk)
                        else:
                            ready.unregister(0)
                            conn.shutdown(socket.SHUT_WR)
                    else:
                        chunk = conn.recv(65536)
                        if not chunk:
                            return
                        sys.stdout.buffer.write(chunk)
                        sys.stdout.buffer.flush()


def operator(path, command, *, retrieval_only=False):
    parent = path.parent
    details = parent.stat()
    if (details.st_uid != os.getuid() or stat.S_IMODE(details.st_mode) != 0o700
            or path.exists() or path.is_symlink()):
        raise ValueError('Socket needs a fresh path in an operator-owned mode 0700 directory')
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as listener:
        listener.bind(str(path))
        try:
            listener.listen(1)
            listener.settimeout(120)
            print('control_socket_ready', flush=True)
            peer, _ = listener.accept()
            with peer, subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=subprocess.DEVNULL, bufsize=0) as proc:
                try:
                    def exchange(raw, reply):
                        proc.stdin.write(raw)
                        if not reply:
                            return None
                        with selectors.DefaultSelector() as ready:
                            ready.register(proc.stdout, selectors.EVENT_READ)
                            if not ready.select(60):
                                raise TimeoutError('Dedicated upstream did not respond')
                        output = proc.stdout.readline(MAX_LINE + 1)
                        if len(output) > MAX_LINE or not output.endswith(b'\n'):
                            raise ValueError('Invalid upstream frame')
                        return output

                    bridge = PilotBridge(exchange, retrieval_only=retrieval_only)
                    peer.settimeout(120)
                    with peer.makefile('rb') as inbox:
                        while raw := inbox.readline(MAX_LINE + 1):
                            if len(raw) > MAX_LINE or not raw.endswith(b'\n'):
                                raise ValueError('Invalid client frame')
                            reply = bridge.client_line(raw)
                            if reply is not None:
                                peer.sendall(reply)
                    peer.shutdown(socket.SHUT_WR)
                    print(json.dumps({'client_finished': True, 'denied_tool_calls': bridge.denied_calls}),
                          flush=True)
                    if not retrieval_only and sys.stdin.readline().strip() == 'close':
                        answer = json.loads(bridge.close_episode())
                        ok = isinstance(answer.get('result'), dict) and not answer['result'].get('isError')
                        print(json.dumps({'operator_close_acknowledged': ok}), flush=True)
                    proc.stdin.close()
                    if proc.wait(timeout=30):
                        raise RuntimeError('Dedicated upstream did not exit cleanly')
                finally:
                    if proc.poll() is None:
                        proc.kill()
                        proc.wait(timeout=10)
        finally:
            path.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest='mode', required=True)
    for mode in ('client', 'operator'):
        sub = modes.add_parser(mode)
        sub.add_argument('socket', type=Path)
        if mode == 'operator':
            sub.add_argument('--retrieval-only', action='store_true')
            sub.add_argument('upstream', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if args.mode == 'client':
        client(args.socket)
    elif args.upstream:
        operator(args.socket, args.upstream, retrieval_only=args.retrieval_only)
    else:
        parser.error('operator requires a dedicated synthetic upstream command')


if __name__ == '__main__':
    main()
