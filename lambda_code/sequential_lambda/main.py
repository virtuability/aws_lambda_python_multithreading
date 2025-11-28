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


@tracer.capture_lambda_handler
@logger.inject_lambda_context
def handler(_: dict, context: LambdaContext):
    # Process each object one by one
    for i in range(10):
        object_content = download_content_from_s3(
            bucket_name=SOURCE_BUCKET_NAME, object_key="source_obj"
        )

        upload_content_to_s3(
            bucket_name=DESTINATION_BUCKET_NAME,
            object_key=f"destination_obj_sequential_{i}",
            content=object_content,
        )
