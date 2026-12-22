import os
import logging
import time
import random
import asyncio
import requests
from dotenv import load_dotenv
from api.order.models import Order
from apscheduler.schedulers.background import BackgroundScheduler
import atexit


load_dotenv("config/.env")

from flask import Flask, jsonify  # noqa: E402
from werkzeug.exceptions import RequestEntityTooLarge  # noqa: E402
from flask_cors import CORS  # noqa: E402
from .db.setup import db_connect  # noqa: E402
from api.user import views as user  # noqa: E402
from api.alert import views as alert  # noqa: E402
from api.record import views as record  # noqa: E402
from api.event import views as event  # noqa: E402
from api.analysis import views as analysis  # noqa: E402
from api.order import views as order  # noqa: E402
from api.model import views as model  # noqa: E402
from api.rate_limiter.rate_limiter import limiter  # noqa: E402
from api.util.util import (  # noqa: E402
    get_subprocesses_ids,
    log_file_system_disk_free,
    log_resource_usage,
    measure_latency,
    return_random_int,
)
from api.exception.models import (  # noqa: E402
    UnauthorizedException,
    BadRequestException,
)
from api.common.constants import MAX_REQUEST_FILE_SIZE  # noqa: E402


app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_REQUEST_FILE_SIZE
limiter.init_app(app)


CORS(
    app,
    resources={
        r"/*": {
            "origins": [
                "http://127.0.0.1:5173",
                "http://localhost:5173",
                "https://main--steady-dasik-4bf816.netlify.app",
            ]
        }
    },
)
app.register_blueprint(user.bp, url_prefix="/api")
app.register_blueprint(alert.bp, url_prefix="/api")
app.register_blueprint(record.bp, url_prefix="/api")
app.register_blueprint(event.bp, url_prefix="/api")
app.register_blueprint(analysis.bp, url_prefix="/api")
app.register_blueprint(model.bp, url_prefix="/api")
app.register_blueprint(order.bp, url_prefix="/api")


logging.basicConfig(level=logging.INFO)


@app.errorhandler(UnauthorizedException)
@app.errorhandler(BadRequestException)
def handle_unauthorized_exception(e):
    return e.generate_exception_response()


@app.errorhandler(RequestEntityTooLarge)
def handle_request_too_large(_):
    return jsonify({"errors": [{"message": "Uploaded file exceeds the 10 MB size limit"}]}), 413


if os.environ.get("MONGO_DB_CONNECTION_STRING"):
    db_connect()

log_file_system_disk_free()


@app.route("/async")
async def get_random_int():
    start_time = time.perf_counter()
    futures = [return_random_int(x=x) for x in range(random.randint(1, 5))]
    results = await asyncio.gather(*futures)
    response = [{"result": i} for i in results]
    end_time = time.perf_counter()
    formatted_time_taken = "{:.2f}".format(round(end_time - start_time, 2))
    logging.info(f"Time taken: {formatted_time_taken}")
    return jsonify(response)


@app.route("/random")
def get_random_int_http_request():
    response = requests.get(
        "https://www.randomnumberapi.com/api/v1.0/random?min=100&max=1000"
    )
    if response.status_code == 200:
        random_num = response.json()[0]
        return jsonify({"random_num": random_num}), 200
    else:
        raise BadRequestException("Get random number failed!", status_code=400)


@app.route("/ping")
def ping():
    return "pong!"


@app.route("/subprocesses-ids")
def subprocesses_ids():
    get_subprocesses_ids()
    return "Ok"


scheduler = BackgroundScheduler()
scheduler.add_job(func=Order.match_orders, trigger="interval", seconds=60 * 60)
scheduler.add_job(
    id="LogResourceUsageTask",
    func=log_resource_usage,
    trigger="interval",
    seconds=60 * 60,
)
scheduler.add_job(
    id="MeasureLatency",
    func=measure_latency,
    args=["example.com", 443],
    trigger="interval",
    seconds=60 * 60,
)
scheduler.start()
atexit.register(lambda: scheduler.shutdown())

# cloud_storage_connector = CloudStorageConnector(
#     bucket_name=analysis.ASSETS_PLOTS_BUCKET_NAME
# )
# blob_public_url = cloud_storage_connector.upload_json_file(
#     "ticker_symbols.json", "data/ticker_symbols.json"
# )

# logging.info(f"Uploaded ticket symbol JSON file blob: {blob_public_url}")
