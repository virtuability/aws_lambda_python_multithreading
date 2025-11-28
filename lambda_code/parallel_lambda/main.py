from concurrent.futures import ThreadPoolExecutor, as_completed
from os import environ

import boto3
from aws_lambda_powertools import Logger, Tracer
from aws_lambda_powertools.utilities.typing import LambdaContext
from botocore.response import StreamingBody

tracer = Tracer()
logger = Logger()

s3_client = boto3.client("s3")

SOURCE_BUCKET_NAME = environ.get("SOURCE_BUCKET_NAME")
DESTINATION_BUCKET_NAME = environ.get("DESTINATION_BUCKET_NAME")

MAX_WORKERS = 5


def download_content_from_s3(bucket_name: str, object_key: str) -> str:
    response = s3_client.get_object(Bucket=bucket_name, Key=object_key)
    body: StreamingBody = response["Body"]

    return body.read().decode(
        "utf-8"
    )  # Read ALL the object content, this will be loaded in memory


def upload_content_to_s3(bucket_name: str, object_key: str, content: bytes):
    s3_client.put_object(
        Bucket=bucket_name,
        Key=object_key,
        Body=content,
    )


def download_and_upload(destination_object_key: str):
    # Download the content from S3
    object_content = download_content_from_s3(
        bucket_name=SOURCE_BUCKET_NAME, object_key="source_obj"
    )

    # Upload the content to another S3 bucket
    upload_content_to_s3(
        bucket_name=DESTINATION_BUCKET_NAME,
        object_key=destination_object_key,
        content=object_content,
    )

    return destination_object_key


@tracer.capture_lambda_handler
@logger.inject_lambda_context
def handler(_: dict, _context: LambdaContext):
    # Parallelise the execution (even though Python is single thread)
    # to speed up the process
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = [
            executor.submit(download_and_upload, f"destination_obj_parallel_{i}")
            for i in range(10)
        ]
        for future in as_completed(futures):
            destination_object_key = future.result()
            logger.debug(f"Upload completed for `{destination_object_key}`!")
