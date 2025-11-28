from aws_cdk import Duration, Stack
from aws_cdk import aws_iam as iam
from aws_cdk import aws_lambda as _lambda
from constructs import Construct


class LambdaFunctionStack(Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        function_name: str,
        code_path: str,
        **kwargs,
    ):
        super().__init__(scope, construct_id, **kwargs)

        self._build_lambda_function(function_name, code_path)

    def _build_lambda_function(self, function_name: str, code_path: str):
        powertool_layer = _lambda.LayerVersion.from_layer_version_arn(
            self,
            "PowertoolsLayer",
            layer_version_arn=f"arn:aws:lambda:{self.region}:017000801446:layer:AWSLambdaPowertoolsPythonV3-python312-arm64:25",
        )

        fn = _lambda.Function(
            self,
            "LambdaFunction",
            function_name=function_name,
            code=_lambda.Code.from_asset(path=code_path),
            handler="main.handler",
            architecture=_lambda.Architecture.ARM_64,
            runtime=_lambda.Runtime.PYTHON_3_12,
            timeout=Duration.minutes(5),
            memory_size=1769,
            tracing=_lambda.Tracing.ACTIVE,
            environment={
                "DESTINATION_BUCKET_NAME": f"{self.account}-destination-bucket",
                "SOURCE_BUCKET_NAME": f"{self.account}-source-bucket",
            },
            layers=[powertool_layer],            
        )

        fn.add_to_role_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "s3:GetObject",
                    "s3:PutObject",
                    "s3:AbortMultipartUpload",
                    "s3:ListMultipartUploadParts",
                ],
                resources=[
                    f"arn:aws:s3:::{self.account}-destination-bucket/*",
                    f"arn:aws:s3:::{self.account}-source-bucket/*",
                ],
            )
        )

        fn.add_to_role_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "s3:ListBucketMultipartUploads",
                    "s3:LiListBucket",
                ],
                resources=[
                    f"arn:aws:s3:::{self.account}-destination-bucket",
                    f"arn:aws:s3:::{self.account}-source-bucket",
                ],
            )
        )
