import os

from strands.models.bedrock import BedrockModel


def load_model() -> BedrockModel:
    """Bedrock model from the environment, so no model id or region is hard-coded."""
    model_id = os.environ.get("BEDROCK_MODEL_ID")
    if not model_id:
        raise RuntimeError("BEDROCK_MODEL_ID is not set")
    return BedrockModel(model_id=model_id, region_name=os.environ.get("AWS_REGION"))
