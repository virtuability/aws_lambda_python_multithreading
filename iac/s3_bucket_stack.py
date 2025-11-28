from aws_cdk import RemovalPolicy, Stack
from aws_cdk import aws_s3 as s3
from constructs import Construct


class S3BucketStack(Stack):
    def __init__(
        self, scope: Construct, construct_id: str, bucket_name_suffix: str, **kwargs
    ):
        super().__init__(scope, construct_id, **kwargs)

        bucket_name = f"{self.account}-{bucket_name_suffix}"
        self._build_s3_bucket(bucket_name)

    def _build_s3_bucket(self, bucket_name):
        _ = s3.Bucket(
            self,
            "Bucket",
            bucket_name=bucket_name,
            access_control=s3.BucketAccessControl.PRIVATE,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            encryption=s3.BucketEncryption.S3_MANAGED,
            auto_delete_objects=True,
            versioned=False,
            removal_policy=RemovalPolicy.DESTROY,
        )
