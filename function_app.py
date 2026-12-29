"""Public site and internal timer. Both publish through the same coordinator."""
import logging
import azure.functions as az
from cloud import Ledger
from review import Busy
from transfer import publish
from workroom import create_app

app = az.FunctionApp(http_auth_level=az.AuthLevel.ANONYMOUS)
ledger = Ledger()
site = az.WsgiMiddleware(create_app(ledger, online=True).wsgi_app)


@app.function_name(name="Proofreader")
@app.route(route="{*route}", methods=["GET","HEAD","POST"])
def web(req: az.HttpRequest, context: az.Context) -> az.HttpResponse:
    return site.handle(req, context)


@app.function_name(name="LibraryTransfer")
@app.timer_trigger(schedule="%PURL_CLOCK%", arg_name="clock",
                   run_on_startup=False, use_monitor=True)
def scheduled(clock: az.TimerRequest) -> None:
    try:
        logging.info("Library update %s", publish(ledger, "timer"))
    except Busy:
        logging.info("Another publisher is active. Pending work stays in the table.")
