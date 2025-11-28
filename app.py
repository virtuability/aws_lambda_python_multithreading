#!/usr/bin/env python3

import aws_cdk as cdk

from iac.lambda_function_stack import LambdaFunctionStack
from iac.s3_bucket_stack import S3BucketStack

app = cdk.App()

S3BucketStack(app, "DestinationBucketStack", bucket_name_suffix="destination-bucket")

S3BucketStack(app, "SourceBucketStack", bucket_name_suffix="source-bucket")

LambdaFunctionStack(
    app,
    "SequentialLambdaStack",
    function_name="SequentialLambda",
    code_path="./lambda_code/sequential_lambda",
)

LambdaFunctionStack(
    app,
    "ParallelLambdaStack",
    function_name="ParallelLambda",
    code_path="./lambda_code/parallel_lambda",
)

LambdaFunctionStack(
    app,
    "ParallelMultipartLambdaStack",
    function_name="ParallelMultipartLambda",
    code_path="./lambda_code/parallel_multipart_lambda",
)

app.synth()
