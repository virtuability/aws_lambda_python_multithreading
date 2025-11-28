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

MAX_WORKERS = 10


def get_object_body_from_s3(bucket_name: str, object_key: str) -> StreamingBody:
    response = s3_client.get_object(Bucket=bucket_name, Key=object_key)
    body: StreamingBody = response["Body"]

    return body  # DO NOT read the body, this will consume all the memory


def upload_part_to_s3(
    bucket_name: str, object_key: str, content: bytes, upload_id: str, part_number: int
):
    upload_part_response = s3_client.upload_part(
        Bucket=bucket_name,
        Key=object_key,
        Body=content,
        PartNumber=part_number,
        UploadId=upload_id,
    )

    # Return the response, this is needed to complete the multipart upload...
    return {"ETag": upload_part_response["ETag"], "PartNumber": part_number}


def download_and_upload(destination_object_key: str):
    # Stream the content from S3
    body_stream = get_object_body_from_s3(
        bucket_name=SOURCE_BUCKET_NAME, object_key="source_obj"
    )

    # Create a new multipart upload request
    create_multipart_upload_response = s3_client.create_multipart_upload(
        Bucket=DESTINATION_BUCKET_NAME, Key=destination_object_key
    )

    multipart_upload_id = create_multipart_upload_response["UploadId"]
    uploaded_parts = []

    try:
        # Read the content chunk by chunk
        for chunk in body_stream.iter_chunks(10000000):  # ~10MB
            # Send each chunk/part to S3
            part_number = len(uploaded_parts) + 1
            uploaded_parts.append(
                upload_part_to_s3(
                    bucket_name=DESTINATION_BUCKET_NAME,
                    object_key=destination_object_key,
                    content=chunk,
                    upload_id=multipart_upload_id,
                    part_number=part_number,
                )
            )

    except Exception:
        logger.exception("An error occurred during the upload of an object...")

        # In case of error abort the multipart upload request to avoid charges
        s3_client.abort_multipart_upload(
            Bucket=DESTINATION_BUCKET_NAME,
            Key=destination_object_key,
            UploadId=multipart_upload_id,
        )

        raise

    # Finally complete the multipart upload
    s3_client.complete_multipart_upload(
        Bucket=DESTINATION_BUCKET_NAME,
        Key=destination_object_key,
        UploadId=multipart_upload_id,
        MultipartUpload={
            "Parts": uploaded_parts  # You need to specify all the parts that have completed...
        },
    )

    return destination_object_key


@tracer.capture_lambda_handler
@logger.inject_lambda_context
def handler(_: dict, _context: LambdaContext):
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = [
            executor.submit(download_and_upload, f"destination_obj_multipart_{i}")
            for i in range(10)
        ]

        error = False

        for future in as_completed(futures):
            try:
                destination_object_key = future.result()
                logger.debug(f"Upload completed for `{destination_object_key}`!")
            except Exception:
                logger.exception("An error occurred.")
                error = True

        if error:
            raise Exception("One or more errors occurred.")
