"""Start a private loopback demo with an optional accelerated timer."""
from argparse import ArgumentParser
from threading import Thread, Event
from waitress import serve
from memory import Memory
from review import Busy
from transfer import publish
from workroom import create_app

if __name__ == "__main__":
    p = ArgumentParser()
    p.add_argument("--port", default=6066, type=int)
    p.add_argument("--seconds", default=28800, type=int)
    args = p.parse_args()
    if args.seconds < 5:
        p.error("Allow at least 5 seconds.")
    stop, box = Event(), Memory()

    def loop():
        while not stop.wait(args.seconds):
            try:
                publish(box,"timer")
            except Busy:
                pass

    Thread(target=loop, daemon=True).start()
    try:
        serve(create_app(box), host="127.0.0.1", port=args.port, threads=8)
    finally:
        stop.set()
